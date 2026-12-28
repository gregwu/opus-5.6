"""Step 4: divergence as an ENTRY FILTER on the Double RSI / MACD buys.
Bullish divergence (rustish): swing low = bar whose low is strictly below the lows of the 5 bars before it
and not undercut by the 1 bar after (confirm bar). Two consecutive swing lows 5..60 bars apart, later price
low LOWER, indicator (RSI14 or MACD line) HIGHER. Known at the later low's confirm bar close.
Filter: divergence confirmed within the last N=5 bars (FIXED BEFORE LOOKING) before a buy signal.
Usage: python3 step4.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))
import numpy as np, pandas as pd
from engine import (load_1m, rth_bucket, daily, pctb_level, wilder_rsi, ema, macd_line,
                    cross_over, cross_under, TICKERS, H1, H2)

N_FILTER = 5  # fixed before looking

def swing_lows(low, ind, lo_win=5, gap_min=5, gap_max=60):
    """Return boolean Series on bars index: True at confirm bar of a bullish divergence."""
    L = low.values; I = ind.values; n = len(L)
    is_sl = np.zeros(n, bool)
    for i in range(lo_win, n - 1):
        # strictly below lows of the 5 bars before
        if all(L[i] < L[i - k] for k in range(1, lo_win + 1)):
            if L[i] <= L[i + 1]:  # not undercut by the 1 bar after
                is_sl[i] = True
    sl_idx = np.where(is_sl)[0]
    div = np.zeros(n, bool)
    for a in range(len(sl_idx)):
        for b in range(a + 1, len(sl_idx)):
            i, j = sl_idx[a], sl_idx[b]
            if j - i < gap_min or j - i > gap_max:
                continue
            if L[j] < L[i] and I[j] > I[i]:
                div[j] = True  # known at confirm bar j
    return pd.Series(div, index=low.index)

def build(t, tf_buy, mode="rsi"):
    """Return (bb, buy_sig, div_sig) for one ticker on one buy timeframe."""
    d = load_1m(t)
    bb = rth_bucket(d, tf_buy)
    if mode == "rsi":
        ind = wilder_rsi(bb["close"], 14)
    else:
        ind = macd_line(bb["close"], 12, 26)
    div = swing_lows(bb["low"], ind)
    f = wilder_rsi(bb["close"], 14); s = wilder_rsi(bb["close"], 50)
    buy = cross_over(f, s).fillna(False)
    return bb, buy, div, ind

def tstat(r):
    r = np.asarray(r, float)
    if len(r) < 2 or r.std(ddof=1) == 0: return np.nan
    return r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))

def daily_t(tr, s, e):
    sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
    byday = sub.groupby(sub["entry_ts"].dt.date)["net"].mean()
    return len(byday), byday.mean(), tstat(byday)

def half_report(tr, label):
    print(f"--- {label} ---")
    for hname, (s, e) in [("H1", H1), ("H2", H2)]:
        sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
        if len(sub) == 0:
            print(f"{hname}: trades=0"); continue
        n, m, t = daily_t(tr, s, e)
        print(f"{hname}: trades={len(sub)} mean={100*sub['net'].mean():+.3f}% "
              f"trade_t={tstat(sub['net']):+.2f} days={n} daily_t={t:+.2f}")

def main():
    from engine import simulate
    for tf_buy in [30, 240]:
        for mode, ind_name in [("rsi", "RSI14"), ("macd", "MACD-line")]:
            rows_all, rows_div = [], []
            for t in TICKERS:
                bb, buy, div, ind = build(t, tf_buy, mode)
                # full double-rsi simulation (defaults, cross/cross) but tag each trade
                # with whether a divergence was confirmed within N bars before the buy signal bar
                f = wilder_rsi(bb["close"], 14); s = wilder_rsi(bb["close"], 50)
                buy_sig = cross_over(f, s).fillna(False)
                # divergence within last N bars at bar i: any div[j] True for j in [i-N, i]
                divwin = div.rolling(N_FILTER + 1).max().astype(bool)  # includes bar i
                buy_f = buy_sig & divwin
                # simulate both (same sell logic: cross under on 4h for tf30 buys? use engine default map)
                # keep it simple: same tf for buy and sell (cross/cross) to isolate the filter effect
                sell_sig = cross_under(f, s).fillna(False)
                tr_all = simulate(bb, buy_sig, sell_sig)
                tr_div = simulate(bb, buy_f, sell_sig)
                tr_all["div"] = False; tr_div["div"] = True
                rows_all.append(tr_all); rows_div.append(tr_div)
            tr_all = pd.concat(rows_all, ignore_index=True)
            tr_div = pd.concat(rows_div, ignore_index=True)
            print(f"===== buy_tf={tf_buy} indicator={ind_name} =====")
            half_report(tr_all, f"NO filter (all buys)")
            half_report(tr_div, f"divergence in last {N_FILTER} bars")
            # how many buys have a divergence in window (coverage)
            print()

if __name__ == "__main__":
    main()