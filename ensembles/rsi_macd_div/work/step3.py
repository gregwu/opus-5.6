"""Step 3: MACD forms of Double RSI (12/26/9 and 5/34/5) and sell_rule below vs cross.
Usage: python3 step3.py"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))
import numpy as np, pandas as pd
from engine import run_ticker, TICKERS, H1, H2

GROUPS = {"SOXL": ["SOXL"],
          "volatile": ["AMD","MU","NVDA","SNDK","LITE","MRVL","INTC","TSLA"],
          "mega": ["AAPL","MSFT","META","AVGO","GOOG","GOOGL","AMZN"],
          "index": ["IWM","QQQ","SPY","SPCX"]}
TK2G = {t: g for g, ts in GROUPS.items() for t in ts}

def tstat(r):
    r = np.asarray(r, float)
    if len(r) < 2 or r.std(ddof=1) == 0: return np.nan
    return r.mean() / (r.std(ddof=1) / np.sqrt(len(r)))

def daily_t(tr, s, e):
    sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
    byday = sub.groupby(sub["entry_ts"].dt.date)["net"].mean()
    return len(byday), byday.mean(), tstat(byday)

def report(tr, label):
    tr = tr.copy(); tr["group"] = tr["ticker"].map(TK2G)
    print(f"--- {label} ---")
    for hname, (s, e) in [("H1", H1), ("H2", H2)]:
        sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
        n, m, t = daily_t(tr, s, e)
        print(f"{hname}: trades={len(sub)} mean={100*sub['net'].mean() if len(sub) else 0:+.3f}% "
              f"trade_t={tstat(sub['net']) if len(sub)>1 else float('nan'):+.2f} "
              f"days={n} daily_t={t:+.2f}")
    for g in ["volatile", "mega", "index"]:
        sub = tr[tr["group"] == g]
        r1 = daily_t(sub, *H1); r2 = daily_t(sub, *H2)
        print(f"  group {g:9s} H1 days={r1[0]} daily_t={r1[2]:+.2f} | H2 days={r2[0]} daily_t={r2[2]:+.2f}")

def main():
    variants = [("macd12", "cross", "MACD 12/26/9 cross/cross"),
                ("macd12", "below", "MACD 12/26/9 cross-buy / below-sell"),
                ("macd5",  "cross", "MACD 5/34/5 cross/cross"),
                ("macd5",  "below", "MACD 5/34/5 cross-buy / below-sell")]
    for mode, sr, label in variants:
        alltr = []
        for t in TICKERS:
            alltr.append(run_ticker(t, mode=mode, sell_rule=sr))
        alltr = pd.concat(alltr, ignore_index=True)
        alltr.to_csv(f"ensembles/rsi_macd_div/work/drs_{mode}_{sr}_trades.csv", index=False)
        report(alltr, label)
        print()

if __name__ == "__main__":
    main()