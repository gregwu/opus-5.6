"""Step 5: divergence ALONE on 1h/4h/daily bars. Buy at next bar open after the confirm bar,
hold K bars (FIXED BEFORE LOOKING: 1h K=7, 4h K=5, daily K=5) or until MACD line crosses under signal.
Usage: python3 step5.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))
import numpy as np, pandas as pd
from engine import load_1m, rth_bucket, daily, wilder_rsi, ema, macd_line, cross_under, TICKERS, H1, H2
from step4 import swing_lows, tstat, daily_t

K_FIX = {60: 7, 240: 5, 1440: 5}  # hold K bars, fixed before looking

def sim_hold(bars, buy_sig, macd_line_s, macd_sig_s, K):
    """Enter next bar open after buy signal; exit at min(K bars later, MACD cross under) open."""
    o = bars["open"].values; c = bars["close"].values
    bs = buy_sig.values; cu = cross_under(macd_line_s, macd_sig_s).fillna(False).values
    n = len(o); trades = []
    i = 0
    while i < n - 1:
        if bs[i]:
            ei = i + 1
            if ei >= n: break
            ep = o[ei]; es = bars.index[ei]
            # exit: K bars after entry bar, or first MACD cross-under at/after entry, whichever first
            exit_i = None
            for j in range(ei, min(ei + K, n - 1) + 1):
                if cu[j] and j > ei:
                    exit_i = j; break
            if exit_i is None:
                exit_i = min(ei + K, n - 1)
            if exit_i + 1 < n:
                xp = o[exit_i + 1]; xt = bars.index[exit_i + 1]
            else:
                xp = c[-1]; xt = bars.index[-1]
            net = (1 - 0.001) / (1 + 0.001) * xp / ep - 1
            trades.append((es, xt, ep, xp, net))
            i = exit_i + 1
        else:
            i += 1
    return pd.DataFrame(trades, columns=["entry_ts", "exit_ts", "entry_price", "exit_price", "net"])

def half_report(tr, label):
    print(f"--- {label} ---")
    for hname, (s, e) in [("H1", H1), ("H2", H2)]:
        sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
        if len(sub) == 0:
            print(f"{hname}: trades=0"); continue
        n, m, t = daily_t(tr, s, e)
        print(f"{hname}: trades={len(sub)} mean={100*sub['net'].mean():+.3f}% "
              f"trade_t={tstat(sub['net']):+.2f} days={n} daily_t={t:+.2f}")

def daily_bars(d):
    db = daily(d)
    return db

def main():
    configs = [("1h", 60, "rsi"), ("1h", 60, "macd"),
               ("4h", 240, "rsi"), ("4h", 240, "macd"),
               ("daily", 1440, "rsi"), ("daily", 1440, "macd")]
    for name, tf, mode in configs:
        K = K_FIX[tf]
        rows = []
        for t in TICKERS:
            d = load_1m(t)
            if name == "daily":
                bb = daily_bars(d)
            else:
                bb = rth_bucket(d, tf)
            if mode == "rsi":
                ind = wilder_rsi(bb["close"], 14)
            else:
                ind = macd_line(bb["close"], 12, 26)
            div = swing_lows(bb["low"], ind)
            ml = macd_line(bb["close"], 12, 26); ms = ema(ml, 9)
            tr = sim_hold(bb, div, ml, ms, K)
            rows.append(tr)
        tr = pd.concat(rows, ignore_index=True)
        tr.to_csv(f"ensembles/rsi_macd_div/work/div_alone_{name}_{mode}.csv", index=False)
        half_report(tr, f"divergence alone {name} {mode} (hold<={K} bars or MACD cross-under)")
        print()

if __name__ == "__main__":
    main()