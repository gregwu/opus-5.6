"""backtests/premarket_div_sweep.py: the premarket divergence + MACD cross card, swept, PRACTICE ONLY (2026-12-26).

    .venv/bin/python backtests/premarket_div_sweep.py data/minute_sip [--log]

Card: ideas/premarket_div_macd_cross.md (the human's rule, 2026-12-26). Divergence code is a port of rustish
trading-platform/apps/server/src/macd_divergence.rs `all_divergences` (PIVOT_BARS 5 strict on the left, `right`
confirm bars not undercut, swings 5..60 bars apart, known at the close of bar pivot + right), with its `ema`
(seeded with the first value), `macd_line` (NaN before slow + signal) and `wilder_rsi`.

Rule, all times Pacific (the data is UTC; DST handled by tz conversion), all read at bar CLOSES:
  qualify  a bullish divergence (second swing low lower in price, oscillator higher) whose confirm bar closes
           05:30-06:30 PT (the hour before the 06:30 open), on the chosen oscillator
  entry    a bar closing 06:00-09:00 PT, at or after the qualifying confirm bar, where the MACD line is below 0
           and crosses above its signal line (prior bar under it, this bar at or over it) -> buy the NEXT bar's open
  exit     the first close (from the entry bar on) where the MACD line crosses below its signal -> sell the NEXT
           bar's open; else the close of the last bar ending by 13:00 PT. One trade per ticker per day.
  costs    0.1% per side.

The grid, fixed BEFORE running (each cell one trial; nothing tuned after seeing results), per the human's ask
"1m or 5m, macd window length, rsi div or macd div":
  bars   1m | 5m (5m built from 1m on the clock, so 5m bars start on :00, :05, ...)
  MACD   12/26/9 (standard) | 5/34/5 (rustish config.json) | 8/21/5 (in between)
  div    rsi (Wilder RSI 14) | macd (the MACD line of that setting) | either
Verdict (the desk's): net t per trade > max(3, luck bar of all trials), daily-average t > 2, >= 100 trades.
The halves (first / second half of practice days) are printed too: a real edge should show in both.
"""
import argparse, itertools, os, sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fast_drop_variants import load, score  # noqa: E402  (load refuses exam rows)
from run import tstat  # noqa: E402

PIVOT_BARS, MIN_GAP, MAX_GAP, RIGHT, RSI_N, FEE = 5, 5, 60, 1, 14, 0.0   # no cost in testing (greg, 2026-12-28)
QUAL = (5 * 60 + 30, 6 * 60 + 30)   # confirm bar CLOSE in [05:30, 06:30] PT
ENTRY = (6 * 60, 9 * 60)            # signal bar CLOSE in [06:00, 09:00] PT
FLAT = 13 * 60                      # last bar must CLOSE by 13:00 PT
GRID = list(itertools.product((1, 5), ((12, 26, 9), (5, 34, 5), (8, 21, 5)), ("rsi", "macd", "either")))


def ema(v, n):
    """rustish `ema`: seeded with the first value."""
    k, out = 2.0 / (n + 1.0), np.empty(len(v))
    for i, x in enumerate(v):
        out[i] = x if i == 0 else x * k + out[i - 1] * (1 - k)
    return out


def macd(close, cfg):
    """(MACD line, signal line); NaN before bar slow + signal, as rustish `macd_line`."""
    f, s, g = cfg
    m = ema(close, f) - ema(close, s)
    sig = ema(m, g)
    m[: s + g], sig[: s + g] = np.nan, np.nan
    return m, sig


def wilder_rsi(close, n=RSI_N):
    out = np.full(len(close), np.nan)
    if len(close) < n + 1:
        return out
    d = np.diff(close)
    g, l = np.maximum(d[:n], 0).mean(), np.maximum(-d[:n], 0).mean()
    rsi = lambda g, l: 100.0 if l == 0 else 100 - 100 / (1 + g / l)  # noqa: E731
    out[n] = rsi(g, l)
    for i in range(n, len(d)):
        g = (g * (n - 1) + max(d[i], 0)) / n
        l = (l * (n - 1) + max(-d[i], 0)) / n
        out[i + 1] = rsi(g, l)
    return out


def bull_divergences(low, osc, right=RIGHT):
    """Bullish half of rustish `all_divergences`: list of (pivot, swing). Known at the close of pivot + right."""
    n = len(low)
    s = pd.Series(low)
    left_min = s.shift(1).rolling(PIVOT_BARS).min().values                 # strictly lower than the 5 before
    right_min = s[::-1].shift(1).rolling(right).min().values[::-1] if right else np.full(n, np.inf)
    piv = (low < left_min) & ~(right_min < low)                            # not undercut by the right bars
    piv[: PIVOT_BARS] = False
    piv[max(n - right, 0):] = False
    out, last = [], None
    for i in np.flatnonzero(piv & np.isfinite(osc)):
        if last is not None and MIN_GAP <= i - last <= MAX_GAP and low[i] < low[last] and osc[i] > osc[last]:
            out.append((int(i), int(last)))
        last = i
    return out


def bars(d, tf):
    if tf == 1:
        return d
    b = d.resample(f"{tf}min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    return b.dropna(subset=["close"])


def trades(d, tf, cfg, div):
    """Trades for one symbol's 1m bars `d` (UTC index) under one grid cell."""
    b = bars(d, tf)
    o, lo, c = b["open"].values, b["low"].values, b["close"].values
    end = (b.index + pd.Timedelta(minutes=tf)).tz_localize("UTC").tz_convert("America/Los_Angeles")
    endm = np.asarray(end.hour * 60 + end.minute)
    day = np.asarray(end.date)
    m, sig = macd(c, cfg)
    gap = m - sig
    up = (m < 0) & (gap >= 0) & (np.roll(gap, 1) < 0)
    dn = (gap < 0) & (np.roll(gap, 1) >= 0)
    up[0] = dn[0] = False

    known = []
    if div in ("rsi", "either"):
        known += [p + RIGHT for p, _ in bull_divergences(lo, wilder_rsi(c))]
    if div in ("macd", "either"):
        known += [p + RIGHT for p, _ in bull_divergences(lo, m)]
    qual = {}  # day -> first confirm-bar index in the pre-open hour
    for k in sorted(set(known)):
        if k < len(c) and QUAL[0] < endm[k] <= QUAL[1] and day[k] not in qual:
            qual[day[k]] = k

    out = []
    for dd, k in qual.items():
        idx = np.flatnonzero((day == dd) & (endm <= FLAT))
        idx = idx[idx >= k]
        sigs = [i for i in idx if up[i] and ENTRY[0] <= endm[i] <= ENTRY[1]]
        if not sigs:
            continue
        i = sigs[0]
        e = i + 1
        if e > idx[-1]:
            continue
        x, px, why = idx[-1], c[idx[-1]], "13:00"
        for j in idx[idx >= e]:
            if dn[j]:
                if j + 1 <= idx[-1]:
                    x, px, why = j + 1, o[j + 1], "macd down"
                else:
                    x, px, why = j, c[j], "macd down at 13:00"
                break
        gross = px / o[e] - 1
        out.append({"signal_at": b.index[i], "entry_at": b.index[e], "entry": o[e], "exit_at": b.index[x],
                    "exit": px, "why": why, "gross": gross, "net": gross - 2 * FEE})
    return out


def halves(tr):
    if len(tr) < 4:
        return 0.0, 0.0
    days = np.sort(pd.to_datetime(tr["entry_at"]).dt.date.unique())
    cut = days[len(days) // 2]
    first = tr[pd.to_datetime(tr["entry_at"]).dt.date < cut]
    second = tr[pd.to_datetime(tr["entry_at"]).dt.date >= cut]
    return float(tstat(first["net"])), float(tstat(second["net"]))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--log", action="store_true", help="log each grid cell as a trial in reports/trials.csv")
    a = ap.parse_args(argv)
    from trials import add, count
    data = load(a.folder)
    span = f"{min(d.index.min() for d in data.values()).date()}..{max(d.index.max() for d in data.values()).date()}"
    for tf, cfg, div in GRID:
        tr = pd.DataFrame([{"symbol": s, **x} for s, d in data.items() for x in trades(d, tf, cfg, div)])
        r = score(tr, count() + 1)
        h1, h2 = halves(tr)
        name = f"premarket_div_macd_cross {tf}m macd{'/'.join(map(str, cfg))} div={div}"
        note = (f"PRACTICE ONLY on SIP 1m {span}, 20 tickers: trades={r['trades']} t={r['t']:.2f}"
                f" daily t={r['t_daily']:.2f} halves t={h1:.2f}/{h2:.2f} bar={r['bar']:.2f}")
        if r["trades"] > 1:
            note += (f" win={r['win']:.0%} mean net={r['mean_net']:+.3%} gross={r['mean_gross']:+.3%}"
                     f" days={r['days']} symbols={r['symbols']}")
        print(f"{name:52} {'PASS' if r['pass'] else 'REJECT':6} {note}", flush=True)
        if a.log:
            add(f"{name} (grid of 18, card ideas/premarket_div_macd_cross.md)", by="quant (Claude)",
                verdict="PASS" if r["pass"] else "REJECT", notes=note)


if __name__ == "__main__":
    main()
