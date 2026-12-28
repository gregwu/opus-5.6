"""scripts/score_rule.py: score ONE agent-written rule. Run by scripts/desk_manager.py INSIDE the offline sandbox
container (docker --network=none, repo mounted read-only), because the rule code was written by a model.

    python scripts/score_rule.py <rule file> <rule name> <data csv> <practice|exam> <trials> [--exam 2026-11-01]

practice  the data is cut to rows BEFORE the exam date before the rule ever sees it; then a no-peek check:
          the signal computed on shorter histories (60% and 80% of the rows) must equal the full signal
          on the shared rows, else the rule sees the future and is rejected.
exam      the full file, run through split_backtest (full-history signal, exam rows scored).
Panel rules (data/sp500_daily.csv): the rule gets the S&P 500 as wide frames {open, high, low, close, volume,
admitted} (dates x tickers) and returns a 0/1 frame; it is scored like backtests/sweep.py (equal weight, 0.1% x
turnover) and must ALSO beat the equal-weight benchmark of the same stocks (excess t > 2), because the universe is
survivor-biased. 'trades' is then the number of entries.
Minute panels (data/minute_sip, a FOLDER of <TICKER>_1m.csv, practice; its exam twin is data/minute): the rule gets
ONE ticker's 1m bars at a time (UTC, pre-market included) and returns a position per bar decided at its close. The
desk turns runs of the same sign into trades: in at the NEXT bar's open, out at the open of the bar after the
position changes (or the last close), 0.1% per side. Scored per trade, pooled over tickers, like rustish imports:
t > bar, daily-average t > 2 (the tickers move together), >= 100 trades. No-peek check: on the 3 tickers with the
most rows, the last 40 days are re-run cut at 6 random minutes; every position before the cut must be the same.
Prints one JSON line: {"mode", "trades", "t", "bar", "pass", "peeks", "error"} (+ "t_excess" for panels,
"t_daily" for minute panels).
"""
import argparse, importlib.util, json, os, sys
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.run import backtest, luck_bar, split_backtest, tstat  # noqa: E402


def load_rules(path):
    spec = importlib.util.spec_from_file_location("agent_rule", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.RULES


def load_rule(path, name):
    return load_rules(path)[name]


def variant_keys(rules, name):
    """The card's rule and its variants: RULES keys `name` and `name__<label>` (a card's sweep), in file order."""
    return [k for k in rules if k == name or k.startswith(name + "__")]


def as_signal(sig, index):
    s = pd.Series(sig, index=index) if not isinstance(sig, pd.Series) else sig.reindex(index)
    return s.astype(float).fillna(0.0).clip(-1, 1)


def peeks(df, fn):
    full = as_signal(fn(df), df.index)
    for frac in (0.6, 0.8):
        part = df.iloc[: int(len(df) * frac)]
        short = as_signal(fn(part), part.index)
        if not short.equals(full.loc[part.index]):
            return True
    return False


def score_panel(df, fn, mode, trials, exam, members):
    from backtests import sweep as SW
    exam = pd.Timestamp(exam)
    bar = max(3.0, luck_bar(trials))
    if mode == "practice":
        df = df[df["date"] < exam]
    p = SW.panel(df, members)
    pos = fn(p).reindex(index=p["close"].index, columns=p["close"].columns).astype(float).fillna(0.0).clip(0, 1)
    if mode == "practice":
        dates = p["close"].index
        for frac in (0.6, 0.8):
            cut = dates[int(len(dates) * frac)]
            q = SW.panel(df[df["date"] < cut], members)
            short = fn(q).reindex(index=q["close"].index, columns=q["close"].columns).astype(float).fillna(0.0).clip(0, 1)
            if not short.equals(pos.loc[short.index, short.columns]):
                return {"mode": mode, "trades": 0, "t": 0.0, "t_excess": 0.0, "bar": bar, "pass": False,
                        "peeks": True, "error": ""}
        period = (str(p["close"].index[0].date()), str((exam - pd.Timedelta(days=1)).date()))
    else:
        period = (str(exam.date()), "2100-01-01")
    bench, _ = SW.portfolio(p, p["admitted"].astype(float))
    s = SW.score(p, pos, bench, period, trials)
    return {"mode": mode, "trades": s["entries"], "t": s["t"], "t_excess": s["t_excess"], "bar": bar,
            "pass": bool(s["pass"]), "peeks": False, "error": ""}


def score(df, fn, mode, trials, exam):
    exam = pd.Timestamp(exam)
    bar = max(3.0, luck_bar(trials))
    if mode == "practice":
        d = df[df.index < exam]
        if peeks(d, fn):
            return {"mode": mode, "trades": 0, "t": 0.0, "bar": bar, "pass": False, "peeks": True, "error": ""}
        pnl, pos = backtest(d, as_signal(fn(d), d.index))
        trades = int((pos.diff().abs().fillna(pos.abs()) > 0).sum())
    else:
        pnl, pos = split_backtest(df, lambda x: as_signal(fn(x), x.index), exam)["exam"]
        trades = int(pos.attrs.get("changes", 0))
    t = float(tstat(pnl))
    return {"mode": mode, "trades": trades, "t": t, "bar": bar, "pass": bool(t > bar and trades >= 100),
            "peeks": False, "error": ""}


MINUTE_EXAM_DIR = "minute"   # data/minute_sip (practice) -> data/minute (exam): same tickers, same format
FEE = 0.0   # per side; no cost in testing (greg, 2026-12-28); was 0.001


def minute_files(folder):
    import glob
    return {os.path.basename(f)[:-len("_1m.csv")]: f for f in sorted(glob.glob(os.path.join(folder, "*_1m.csv")))}


def minute_trades(d, pos, fee=FEE):
    """Trades from a position series on 1m bars: a run of the same nonzero sign is one trade, in at the open of the
    bar after the first bar of the run, out at the open of the bar after the run ends (else the last close)."""
    import numpy as np
    p = np.sign(as_signal(pos, d.index).values)
    o, c, t = d["open"].values, d["close"].values, d.index
    held = np.concatenate([[0.0], p[:-1]])          # what is held DURING bar i: decided at the close of bar i-1
    out, n = [], len(p)
    change = np.flatnonzero(np.diff(np.concatenate([[0.0], held])) != 0)
    for k in change:
        if held[k] == 0:
            continue
        side, e = held[k], k
        j = e + 1
        while j < n and held[j] == side:
            j += 1
        px = o[j] if j < n else c[n - 1]
        gross = side * (px / o[e] - 1)
        out.append({"entry_at": t[e], "exit_at": t[j] if j < n else t[n - 1], "gross": gross, "net": gross - 2 * fee})
    return out


def minute_peeks(fn, data, rng_seed=0):
    import numpy as np
    rng = np.random.default_rng(rng_seed)
    for sym in sorted(data, key=lambda s: -len(data[s]))[:3]:
        d = data[sym]
        d = d[d.index >= d.index[-1] - pd.Timedelta(days=40)]
        full = as_signal(fn(d), d.index)
        for cut in sorted(rng.integers(len(d) // 3, len(d) - 1, 6)):
            part = d.iloc[:cut]
            if not as_signal(fn(part), part.index).equals(full.iloc[:cut]):
                return True
    return False


def score_minutes(folder, fn, mode, trials, exam):
    import numpy as np
    exam = pd.Timestamp(exam)
    bar = max(3.0, luck_bar(trials))
    if mode == "exam":
        folder = os.path.join(os.path.dirname(folder.rstrip("/")), MINUTE_EXAM_DIR)
    data = {}
    for sym, f in minute_files(folder).items():
        d = pd.read_csv(f, index_col=0, parse_dates=True)
        data[sym] = d[d.index < exam] if mode == "practice" else d
    if not data:
        raise FileNotFoundError(f"no *_1m.csv in {folder}")
    if mode == "practice" and minute_peeks(fn, data):
        return {"mode": mode, "trades": 0, "t": 0.0, "t_daily": 0.0, "bar": bar, "pass": False, "peeks": True, "error": ""}
    rows = []
    for sym, d in data.items():
        rows += [{"symbol": sym, **x} for x in minute_trades(d, fn(d))]
    tr = pd.DataFrame(rows, columns=["symbol", "entry_at", "exit_at", "gross", "net"])
    if mode == "exam":
        tr = tr[pd.to_datetime(tr["entry_at"]) >= exam]
    n = len(tr)
    t = float(tstat(tr["net"])) if n > 1 else 0.0
    daily = tr.groupby(pd.to_datetime(tr["entry_at"]).dt.date)["net"].mean() if n else pd.Series(dtype=float)
    td = float(tstat(daily)) if len(daily) > 1 else 0.0
    return {"mode": mode, "trades": n, "t": t, "t_daily": td, "bar": bar, "pass": bool(t > bar and td > 2 and n >= 100),
            "peeks": False, "error": "", "mean_net": float(tr["net"].mean()) if n else 0.0,
            "win": float((tr["net"] > 0).mean()) if n else 0.0, "symbols": int(tr["symbol"].nunique()) if n else 0,
            "days": int(len(daily))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("rule_file")
    ap.add_argument("name")
    ap.add_argument("data")
    ap.add_argument("mode", choices=("practice", "exam"))
    ap.add_argument("trials", type=int)
    ap.add_argument("--exam", default="2026-11-01")
    ap.add_argument("--variants", action="store_true",
                    help="score every RULES key <name> and <name>__*: one JSON line each, trial number = trials + i")
    a = ap.parse_args(argv)
    if a.variants:
        try:
            keys = (variant_keys(load_rules(a.rule_file), a.name) or [a.name])[:12]   # desk_manager.MAX_VARIANTS
        except Exception:
            keys = [a.name]   # the single run below reports the import error
        for k, key in enumerate(keys):
            print(json.dumps({"key": key, **one(a, key, a.trials + k)}), flush=True)
        return
    print(json.dumps(one(a, a.name, a.trials)))


def one(a, name, trials):
    try:
        if os.path.isdir(a.data):
            out = score_minutes(a.data, load_rule(a.rule_file, name), a.mode, trials, a.exam)
        elif os.path.basename(a.data) == "sp500_daily.csv":
            from backtests.sweep import members
            df = pd.read_csv(a.data, parse_dates=["date"])
            out = score_panel(df, load_rule(a.rule_file, name), a.mode, trials, a.exam,
                              members(os.path.join(os.path.dirname(a.data), "sp500_members.csv")))
        else:
            df = pd.read_csv(a.data, index_col=0, parse_dates=True)
            out = score(df, load_rule(a.rule_file, name), a.mode, trials, a.exam)
    except Exception as e:  # report, never crash silently: the manager logs it
        out = {"mode": a.mode, "trades": 0, "t": 0.0, "bar": 0.0, "pass": False, "peeks": False,
               "error": f"{type(e).__name__}: {e}"[:300]}
    return out


if __name__ == "__main__":
    main()
