"""Robustness of MACD 12/26/9 cross/cross Double RSI: per-ticker daily t, per-year, per-level.
Usage: python3 robust12.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd

def tstat(r):
    r = np.asarray(r, float)
    if len(r) < 2 or r.std(ddof=1) == 0: return np.nan
    return r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))

def daily_t(tr, s, e):
    sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
    if len(sub) == 0: return 0, np.nan, np.nan
    byday = sub.groupby(sub["entry_ts"].dt.date)["net"].mean()
    return len(byday), byday.mean(), tstat(byday)

def main():
    tr = pd.read_csv("ensembles/rsi_macd_div/work/drs_macd12_cross_trades.csv", parse_dates=["entry_ts"])
    H1 = ("2024-04-01", "2025-06-30"); H2 = ("2025-07-01", "2026-10-31")
    print("=== per ticker daily t (H1 / H2) ===")
    for t in sorted(tr["ticker"].unique()):
        sub = tr[tr["ticker"] == t]
        n1, m1, t1 = daily_t(sub, *H1); n2, m2, t2 = daily_t(sub, *H2)
        print(f"{t:6s} H1 n={len(sub[sub.entry_ts<=H1[1]]):4d} days={n1:3d} daily_t={t1:+.2f} | "
              f"H2 n={len(sub[sub.entry_ts>=H2[0]]):4d} days={n2:3d} daily_t={t2:+.2f}")
    print()
    print("=== per level daily t ===")
    for k in sorted(tr["level"].unique()):
        sub = tr[tr["level"] == k]
        n1, m1, t1 = daily_t(sub, *H1); n2, m2, t2 = daily_t(sub, *H2)
        print(f"L{k} buy{sub['buy_tf'].iloc[0]}/sell{sub['sell_tf'].iloc[0]}: "
              f"H1 days={n1} daily_t={t1:+.2f} | H2 days={n2} daily_t={t2:+.2f}")
    print()
    print("=== per calendar year daily t (all tickers) ===")
    for y in [2024, 2025, 2026]:
        sub = tr[tr["entry_ts"].dt.year == y]
        s = f"{y}-01-01"; e = f"{y}-12-31"
        n, m, t = daily_t(sub, s, e)
        print(f"{y}: trades={len(sub)} days={n} mean_day={100*m:+.3f}% daily_t={t:+.2f}")
    print()
    print("=== leave-one-ticker-out: daily t of the basket (H1 / H2) ===")
    for drop in sorted(tr["ticker"].unique()):
        sub = tr[tr["ticker"] != drop]
        n1, m1, t1 = daily_t(sub, *H1); n2, m2, t2 = daily_t(sub, *H2)
        print(f"drop {drop:6s}: H1 daily_t={t1:+.2f} | H2 daily_t={t2:+.2f}")

if __name__ == "__main__":
    main()