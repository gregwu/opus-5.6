"""backtests/quick.py: fast backtests and sweeps on data/minute_sip, scored EXACTLY like the desk scores a card.

The guide with examples is backtests/QUICK.md. In short:

    import sys; sys.path.insert(0, ".")
    import backtests.quick as Q
    data = Q.load()                                  # {ticker: 1m bars}, cut before the exam, loaded ONCE
    def rule(d, fast=12, slow=26, sig=9, tf=60):     # one ticker's 1m bars -> position per 1m bar (0/1)
        b = Q.on(d, tf)                              # tf-minute bars, each placed where it is complete
        line, signal = Q.macd(b.close, fast, slow, sig)
        return Q.back(Q.position(Q.cross_up(line, signal), Q.cross_down(line, signal)), d)
    Q.report(Q.score(data, rule))                    # all / half 1 / half 2: trades, mean net, t, daily t
    Q.sweep(data, rule, Q.grid(fast=[5, 8, 12], slow=[26, 34], tf=[30, 60, 240]))

Why it is fast: the data is read once and every setting runs in the same process (rustish's sweep scripts work the
same way); tf bars are cached per ticker. Why its numbers are the desk's: trades come from scripts/score_rule.py's
minute_trades (in at the next bar's open, out at the open after the position ends, no cost since 2026-12-28) and the t and
daily t are the desk's (daily t: one mean return per entry day across tickers).

A sweep picks its best setting on HALF 1 ONLY and then shows that setting's half 2: that half-2 number is the only
fair one. Every setting tried is a trial: the table prints the luck bar for that many settings.
"""
import glob, importlib.util, itertools, math, os, sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.minute_tools import bars as _bars, to_minutes, et_minutes  # noqa: E402
from backtests.run import luck_bar, tstat  # noqa: E402

_spec = importlib.util.spec_from_file_location("score_rule", os.path.join(ROOT, "scripts", "score_rule.py"))
_SR = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_SR)
minute_trades = _SR.minute_trades           # the desk's own trade builder: same fills, same cost (0 since 2026-12-28)

EXAM = pd.Timestamp("2026-11-01")           # never read: load() cuts every file before it
HALVES = {"half 1": ("2024-04-01", "2025-06-30"), "half 2": ("2025-07-01", "2026-10-31")}
MINUTE = os.path.join(ROOT, "data", "minute_sip")


# --- data ----------------------------------------------------------------------------------------------------------
_cache = {}   # (kind, id, len, first, last) -> (the frame, its derived bars): see on()


def load(tickers=None, folder=MINUTE):
    """{ticker: 1m bars} (index: UTC bar START, naive; pre-market included), every row before the exam. Read once per
    script and reuse it for every setting: reading the 20 files is the slow part."""
    out = {}
    for f in sorted(glob.glob(os.path.join(folder, "*_1m.csv"))):
        sym = os.path.basename(f)[:-len("_1m.csv")]
        if tickers and sym not in tickers:
            continue
        d = pd.read_csv(f, index_col=0, parse_dates=True)
        out[sym] = d[d.index < EXAM]
    if not out:
        raise FileNotFoundError(f"no *_1m.csv in {folder}" + (f" for {tickers}" if tickers else ""))
    return out


def rth(d):
    """Regular hours only (09:30-16:00 ET) of 1m bars. Use it BEFORE on() for regular-session bars."""
    key = ("rth", id(d), len(d), d.index[0] if len(d) else None, d.index[-1] if len(d) else None)
    hit = _cache.get(key)
    if hit is None or hit[0] is not d:   # cached like on(): a sweep cuts each ticker once
        m = et_minutes(d.index)
        hit = _cache[key] = (d, d[(m > 570) & (m <= 960)])   # et_minutes is the bar's CLOSE: 09:31 ends the first minute
    return hit[1]


def on(d, tf):
    """tf-minute bars of d (30, 60, 120, 240; 'D' = regular-session daily), each indexed where it is COMPLETE, so a
    value on it is known from that 1m bar on. Cached per (d, tf): a sweep builds each one once."""
    key = (id(d), len(d), d.index[0] if len(d) else None, d.index[-1] if len(d) else None, tf)
    hit = _cache.get(key)
    if hit is None or hit[0] is not d:   # the frame itself is kept with its bars, so its id cannot be reused
        if len(_cache) > 400:
            _cache.clear()
        if tf == "D":
            from backtests.minute_tools import daily
            b = daily(d)
        else:
            b = _bars(d, tf)
        hit = _cache[key] = (d, b)
    return hit[1]


def back(x, d):
    """A value on on(d, tf)'s bars carried back onto d's 1m bars (held until the next): what the rule returns."""
    return to_minutes(pd.Series(x).astype(float), d).fillna(0.0)


def at(flag, d):
    """An EVENT on on(d, tf)'s bars (a cross, a divergence) put on d's 1m bars: True only on the 1m bar where that
    tf bar completes, False elsewhere (back() would hold it for the whole next tf bar)."""
    f = pd.Series(flag).fillna(False).astype(bool)
    return f.reindex(f.index.union(d.index)).fillna(False).reindex(d.index).astype(bool)


# --- indicators (as rustish computes them) --------------------------------------------------------------------------
def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean()


def rsi(x, n=14):
    """Wilder RSI (rustish double_rsi / macd_divergence: smoothing alpha 1/n)."""
    x = pd.Series(x)
    d = x.diff().fillna(0.0)
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, 1e-12))


def macd(x, fast=12, slow=26, sig=9):
    """(MACD line, signal line)."""
    line = ema(x, fast) - ema(x, slow)
    return line, ema(line, sig)


def pctb(x, n=20, k=2.0):
    """Bollinger %B: (close - lower) / (upper - lower), bands SMA(n) +/- k population standard deviations."""
    x = pd.Series(x)
    m, sd = x.rolling(n).mean(), x.rolling(n).std(ddof=0)
    return (x - (m - k * sd)) / (2 * k * sd)


def cross_up(a, b):
    """True on the bar where a closes above b after closing at or below it on the bar before."""
    a, b = pd.Series(a), pd.Series(b)
    return (a > b) & (a.shift(1) <= b.shift(1))


def cross_down(a, b):
    return cross_up(b, a)


def bull_div(low, ind, left=5, confirm=1, gap=(5, 60)):
    """Bullish divergence as rustish defines it (macd_divergence.rs all_divergences), True on the CONFIRM bar of the
    later swing low (when it is first known). A swing low: a low strictly below the `left` lows before it and not
    undercut by the `confirm` bar(s) after it. A divergence: two consecutive swing lows gap[0]..gap[1] bars apart,
    the later price low lower and the indicator at it higher."""
    lo, iv = pd.Series(low).values, pd.Series(ind).values
    n = len(lo)
    out = np.zeros(n, bool)
    prev = None
    for i in range(left, n - confirm):
        if not all(lo[i] < lo[i - k] for k in range(1, left + 1)):
            continue
        if any(lo[i + k] < lo[i] for k in range(1, confirm + 1)):
            continue
        if prev is not None and gap[0] <= i - prev <= gap[1] and lo[i] < lo[prev] and iv[i] > iv[prev] \
                and not (np.isnan(iv[i]) or np.isnan(iv[prev])):
            out[i + confirm] = True
        prev = i
    return pd.Series(out, index=pd.Series(low).index)


# --- positions -----------------------------------------------------------------------------------------------------
def position(entry, exit_):
    """Long (1) from an entry bar until an exit bar, else flat (0). On the same bar the exit wins when in a trade,
    the entry when flat: a long is entered on an entry and left on the next exit."""
    entry, exit_ = pd.Series(entry).fillna(False).astype(bool), pd.Series(exit_).fillna(False).astype(bool)
    s = pd.Series(np.nan, index=entry.index)
    s[exit_] = 0.0
    s[entry & ~exit_] = 1.0
    return s.ffill().fillna(0.0)


def hold(entry, bars):
    """Long for `bars` bars from each entry bar (the entry bar included), on the same bars as `entry`."""
    e = pd.Series(entry).fillna(False).astype(float)
    return (e.rolling(int(bars), min_periods=1).max() > 0).astype(float)


# --- scoring -------------------------------------------------------------------------------------------------------
def trades(data, rule, **kw):
    """All trades of rule(d, **kw) over every ticker, as the desk builds them: symbol, entry_at, exit_at, gross, net."""
    rows = []
    for sym, d in data.items():
        pos = rule(d, **kw)
        rows += [{"symbol": sym, **x} for x in minute_trades(d, pos)]
    tr = pd.DataFrame(rows, columns=["symbol", "entry_at", "exit_at", "gross", "net"])
    tr["entry_at"] = pd.to_datetime(tr["entry_at"])
    return tr


def stats(tr):
    """trades, mean net, trade t, entry days, daily t (one mean per entry day across tickers), win rate."""
    n = len(tr)
    if n < 2:
        return {"trades": n, "mean_net": float(tr["net"].mean()) if n else 0.0, "t": 0.0, "days": n, "t_daily": 0.0,
                "win": float((tr["net"] > 0).mean()) if n else 0.0}
    daily = tr.groupby(tr["entry_at"].dt.date)["net"].mean()
    return {"trades": n, "mean_net": float(tr["net"].mean()), "t": float(tstat(tr["net"])), "days": int(len(daily)),
            "t_daily": float(tstat(daily)) if len(daily) > 1 else 0.0, "win": float((tr["net"] > 0).mean())}


def score(data, rule, **kw):
    """{'all': stats, 'half 1': stats, 'half 2': stats} (+ 'trades': the trade list). 'all' is what the desk scores
    (every row before the exam); the halves are the brief's practice halves."""
    tr = trades(data, rule, **kw)
    out = {"all": stats(tr)}
    for h, (a, b) in HALVES.items():
        m = (tr["entry_at"] >= pd.Timestamp(a)) & (tr["entry_at"] < pd.Timestamp(b) + pd.Timedelta(days=1))
        out[h] = stats(tr[m])
    out["trades"] = tr
    return out


def desk_trials():
    """How many trials the desk has logged (reports/trials.csv): today's luck bar is max(3, luck_bar(that))."""
    p = os.path.join(ROOT, "reports", "trials.csv")
    try:
        return max(0, sum(1 for _ in open(p, encoding="utf-8")) - 1)
    except OSError:
        return 0


def passes(s):
    """The desk's bar on one score(): t > max(3, luck bar) and daily t > 2 overall and in EACH half, >= 100 trades in
    each half. A True here is a reason to write a card, not a pass: plain code scores the card."""
    bar = max(3.0, luck_bar(desk_trials() + 1))
    return all(s[h]["t"] > bar and s[h]["t_daily"] > 2 for h in ("all", "half 1", "half 2")) \
        and all(s[h]["trades"] >= 100 for h in ("half 1", "half 2"))


def report(s, label=""):
    """Print one score() as a small table (a few lines: safe for a small context)."""
    print(f"{label}{' ' if label else ''}bar today: t > {max(3.0, luck_bar(desk_trials() + 1)):.2f}, daily t > 2, "
          f">= 100 trades per half -> {'clears it, write a card' if passes(s) else 'does not clear it'}")
    for h in ("all", "half 1", "half 2"):
        x = s[h]
        print(f"  {h:7s} trades {x['trades']:6d}  mean net {x['mean_net'] * 100:+.3f}%  t {x['t']:+6.2f}  "
              f"days {x['days']:4d}  daily t {x['t_daily']:+6.2f}  win {x['win']:.0%}")


# --- sweeps --------------------------------------------------------------------------------------------------------
def grid(**axes):
    """Every combination of the given settings, as a list of dicts: grid(fast=[5, 12], tf=[30, 60]) -> 4 settings."""
    keys = list(axes)
    return [dict(zip(keys, v)) for v in itertools.product(*(axes[k] for k in keys))]


def sweep(data, rule, settings, top=8, min_trades=100):
    """Score rule(d, **setting) for every setting; rank by HALF 1 daily t only (settings with < min_trades in half 1
    are not ranked); print the top rows with their half 2, the half-1 winner's half 2 (the only fair number), and the
    luck bar for this many settings. Returns the full table (a DataFrame), best half-1 first."""
    rows = []
    for k, st in enumerate(settings):
        s = score(data, rule, **st)
        rows.append({"_k": k, **st, **{f"{h[0]}{h[-1]}_{m}": s[h][m] for h in ("all", "half 1", "half 2")
                               for m in ("trades", "mean_net", "t", "t_daily")}})
    t = pd.DataFrame(rows)
    t = t.rename(columns=lambda c: c.replace("al_", "all_", 1) if c.startswith("al_") else c)
    ok = t[t["h1_trades"] >= min_trades]
    t = pd.concat([ok.sort_values("h1_t_daily", ascending=False), t.drop(ok.index)])
    n = len(settings)
    print(f"{n} settings tried (each one is a trial: the best of {n} worthless settings reaches t ~ "
          f"{luck_bar(n):.2f} by luck alone). Ranked by HALF 1 daily t; half 2 was not used to pick.")
    cols = list(settings[0]) + ["h1_trades", "h1_t", "h1_t_daily", "h2_trades", "h2_t", "h2_t_daily", "h2_mean_net"]
    with pd.option_context("display.width", 200, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
        print(t[cols].head(top).to_string(index=False))
    if len(ok):
        b = t.iloc[0]
        print(f"half-1 winner {settings[int(b['_k'])]}: half 2 t {b['h2_t']:+.2f}, daily t "
              f"{b['h2_t_daily']:+.2f}, {int(b['h2_trades'])} trades <- the fair test of this sweep")
    else:
        print(f"no setting had {min_trades} trades in half 1")
    return t.drop(columns="_k")
