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
Prints one JSON line: {"mode", "trades", "t", "bar", "pass", "peeks", "error"} (+ "t_excess" for panels).
"""
import argparse, importlib.util, json, os, sys
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.run import backtest, luck_bar, split_backtest, tstat  # noqa: E402


def load_rule(path, name):
    spec = importlib.util.spec_from_file_location("agent_rule", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.RULES[name]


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


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("rule_file")
    ap.add_argument("name")
    ap.add_argument("data")
    ap.add_argument("mode", choices=("practice", "exam"))
    ap.add_argument("trials", type=int)
    ap.add_argument("--exam", default="2026-11-01")
    a = ap.parse_args(argv)
    try:
        if os.path.basename(a.data) == "sp500_daily.csv":
            from backtests.sweep import members
            df = pd.read_csv(a.data, parse_dates=["date"])
            out = score_panel(df, load_rule(a.rule_file, a.name), a.mode, a.trials, a.exam,
                              members(os.path.join(os.path.dirname(a.data), "sp500_members.csv")))
        else:
            df = pd.read_csv(a.data, index_col=0, parse_dates=True)
            out = score(df, load_rule(a.rule_file, a.name), a.mode, a.trials, a.exam)
    except Exception as e:  # report, never crash silently: the manager logs it
        out = {"mode": a.mode, "trades": 0, "t": 0.0, "bar": 0.0, "pass": False, "peeks": False,
               "error": f"{type(e).__name__}: {e}"[:300]}
    print(json.dumps(out))


if __name__ == "__main__":
    main()
