"""backtests/fast_drop.py: the rustish Fast drop rule on 1-minute bars, as a trade-level backtest.

    python backtests/fast_drop.py data/minute <trials so far> 2026-11-01

Why a separate module: the rule holds for 60 minutes with a stop under the signal bar's low, which an
on/off position series cannot express. The verdict is the desk's: t-stat of the NET return per trade
(pooled over all symbols) must beat max(3, luck_bar(trials)) with at least 100 trades, split at the exam.

Signal (ported from rustish fast_drop_daily.rs `drop_stats` + `Strategy::passes`, defaults from
strategies/fast_drop_defaults.json), all read at the CLOSE of bar i from bars <= i only:
  red bar, volume >= 4x the mean of the 20 traded bars ending at it, low <= lower BB(20, 2) of their closes,
  bar starts 09:30-12:00 ET, new low of the day (from 04:00 ET), close >= 2.5% under the day's high,
  close >= 1% under the close of ~30 minutes before, RSI(14, Wilder) < 30, close under the "gold" band
  (BB(20, 2) of every 6th close).
Trade: buy at the OPEN of bar i+1; stop = signal low x (1 - 0.3%), filled at min(open, stop) on the first
bar whose low reaches it; else sell at the close of the last bar starting within 60 minutes of entry.
0.1% per side. One position per symbol at a time.
"""
import glob, math, os, sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from run import luck_bar, tstat  # noqa: E402

P = dict(bar_rvol=4.0, from_et=9 * 60 + 30, to_et=12 * 60, off_high_pct=2.5, drop_30m_pct=1.0, rsi_max=30.0,
         hold_min=60, stop_buffer_pct=0.3, fee=0.0)   # no cost in testing (greg, 2026-12-28)


def rule_fast_drop(d, p=P):
    """Fast drop: buy the flush. A heavy-volume red 1-minute bar through the lower band, at a new low of the
    day, well off the high, after a 30-minute slide, oversold on RSI and under the 2-hour band.
    `d`: one symbol's 1m bars (UTC index). Returns a bool Series: signal at the bar's close."""
    c, o, lo, hi, v = d["close"], d["open"], d["low"], d["high"], d["volume"]
    et = d.index.tz_localize("UTC").tz_convert("America/New_York")
    mins = pd.Series(et.hour * 60 + et.minute, index=d.index)
    day = pd.Series(et.date, index=d.index)

    # volume ratio and lower band over TRADED bars only (as rustish's drop_stats): the feed records little
    # pre-market volume, and a zero-volume bar is never a signal
    traded = v > 0
    rvol = (v[traded] / v[traded].rolling(20).mean()).reindex(d.index)
    mid = c[traded].rolling(20).mean().reindex(d.index)
    sd = c[traded].rolling(20).std(ddof=0).reindex(d.index)
    base = (c < o) & (rvol >= p["bar_rvol"]) & (lo <= mid - 2 * sd)

    window = (mins >= p["from_et"]) & (mins < p["to_et"])
    low_before = lo.groupby(day).transform(lambda s: s.cummin().shift(1)).fillna(np.inf)
    new_low = lo < low_before
    day_high = hi.groupby(day).cummax()
    off_high = c / day_high - 1 <= -p["off_high_pct"] / 100

    # close ~30 minutes before: the earliest bar of the same day starting at most 30 minutes before bar i
    ts = pd.Series(d.index, index=d.index)
    ref = pd.Series(np.nan, index=d.index)
    for _, g in ts.groupby(day):
        t = g.values
        k = np.searchsorted(t, t - np.timedelta64(30, "m"), side="left")
        idx = np.arange(len(t))
        ok = k < idx
        vals = np.full(len(t), np.nan)
        vals[ok] = c.loc[g.index].values[k[ok]]
        ref.loc[g.index] = vals
    drop_30m = c / ref - 1 <= -p["drop_30m_pct"] / 100

    diff = c.diff()
    up = diff.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-diff).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    rsi = 100 - 100 / (1 + up / dn)
    oversold = (rsi < p["rsi_max"]) & (dn > 0) & (pd.Series(np.arange(len(d)), index=d.index) >= 60)

    gold = pd.concat([c.shift(6 * n) for n in range(20)], axis=1)
    under_gold = c < gold.mean(axis=1) - 2 * gold.std(axis=1, ddof=0)

    sig = base & window & new_low & off_high & drop_30m.fillna(False) & oversold & under_gold.fillna(False)
    return sig.fillna(False).astype(bool)


RULES = {"fast_drop": rule_fast_drop}


def trades(d, sig, p=P):
    """Trades for one symbol: list of dicts with entry/exit times and prices and the net return."""
    o, lo, c = d["open"].values, d["low"].values, d["close"].values
    t = d.index.values
    out, free = [], 0
    for i in np.flatnonzero(sig.values):
        e = i + 1
        if i < free or e >= len(d):
            continue
        entry, stop = o[e], lo[i] * (1 - p["stop_buffer_pct"] / 100)
        end = t[e] + np.timedelta64(p["hold_min"], "m")
        k, exit_px, why = e, None, "time"
        while k < len(d) and t[k] < end:
            if lo[k] <= stop:
                exit_px, why = min(o[k], stop), "stop"
                break
            k += 1
        if exit_px is None:
            k = k - 1
            exit_px = c[k]
        gross = exit_px / entry - 1
        out.append({"signal_at": t[i], "entry_at": t[e], "entry": entry, "exit_at": t[k], "exit": exit_px,
                    "why": why, "gross": gross, "net": gross - 2 * p["fee"]})
        free = k + 1
    return out


def load(folder):
    data = {}
    for path in sorted(glob.glob(os.path.join(folder, "*_1m.csv"))):
        sym = os.path.basename(path)[:-len("_1m.csv")]
        data[sym] = pd.read_csv(path, index_col=0, parse_dates=True)
    return data


def run(folder, trials, exam, p=P):
    exam = pd.Timestamp(exam)
    rows = []
    for sym, d in load(folder).items():
        for tr in trades(d, rule_fast_drop(d, p), p):
            rows.append({"symbol": sym, **tr})
    tr = pd.DataFrame(rows)
    bar = max(3.0, luck_bar(trials))
    out = {}
    for label, part in (("PRACTICE (before cutoff)", tr[tr.entry_at < exam] if len(tr) else tr),
                        ("EXAM (after cutoff)", tr[tr.entry_at >= exam] if len(tr) else tr)):
        n = len(part)
        t = tstat(part["net"]) if n > 1 else 0.0
        ok = t > bar and n >= 100
        extra = (f" win={(part.net > 0).mean():.0%} mean_net={part.net.mean():+.3%} mean_gross={part.gross.mean():+.3%}"
                 f" stops={(part.why == 'stop').mean():.0%} symbols={part.symbol.nunique()}") if n else ""
        print(f"{label}: trades={n} t={t:.2f} bar={bar:.2f} -> {'PASS' if ok else 'REJECT'}{extra}")
        out[label] = (n, t, ok)
    return tr, out


if __name__ == "__main__":
    folder, trials, exam = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    tr, _ = run(folder, trials, exam)
    if len(tr):
        span = f"{pd.Timestamp(tr.entry_at.min()).date()}..{pd.Timestamp(tr.entry_at.max()).date()}"
        print(f"span of trades: {span}; per symbol: " + ", ".join(f"{s}={n}" for s, n in tr.symbol.value_counts().items()))
