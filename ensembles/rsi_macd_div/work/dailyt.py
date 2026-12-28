"""Daily-t scoring: one return per day for the basket (mean net return of all trades entered that day),
plus per-group daily t. Usage: python3 dailyt.py [trades_csv]"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, pandas as pd

def tstat(r):
    r = np.asarray(r, float)
    if len(r) < 2 or r.std(ddof=1) == 0: return np.nan
    return r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))

def daily_t(tr, s, e):
    sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
    byday = sub.groupby(sub["entry_ts"].dt.date)["net"].mean()
    return len(byday), byday.mean(), tstat(byday)

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else "ensembles/rsi_macd_div/work/double_rsi_defaults_trades.csv"
    tr = pd.read_csv(path, parse_dates=["entry_ts"])
    H1 = ("2024-04-01", "2025-06-30"); H2 = ("2025-07-01", "2026-10-31")
    print(f"file: {path}")
    for hname, (s, e) in [("H1", H1), ("H2", H2)]:
        n, m, t = daily_t(tr, s, e)
        print(f"{hname}: days={n} mean_day_ret={100*m:+.3f}% daily_t={t:+.2f} (trade-level n={len(tr[(tr.entry_ts>=s)&(tr.entry_ts<=e)])}, trade_t={tstat(tr[(tr.entry_ts>=s)&(tr.entry_ts<=e)]['net']):+.2f})")
    # per group daily t
    if "group" not in tr.columns:
        GROUPS = {"SOXL": ["SOXL"],
                  "volatile": ["AMD","MU","NVDA","SNDK","LITE","MRVL","INTC","TSLA"],
                  "mega": ["AAPL","MSFT","META","AVGO","GOOG","GOOGL","AMZN"],
                  "index": ["IWM","QQQ","SPY","SPCX"]}
        tk2g = {t: g for g, ts in GROUPS.items() for t in ts}
        tr["group"] = tr["ticker"].map(tk2g)
    for g in sorted(tr["group"].dropna().unique()):
        sub = tr[tr["group"] == g]
        row = []
        for hname, (s, e) in [("H1", H1), ("H2", H2)]:
            n, m, t = daily_t(sub, s, e)
            row.append(f"{hname} days={n} t={t:+.2f}")
        print(f"group {g:9s}: " + " | ".join(row))

if __name__ == "__main__":
    main()