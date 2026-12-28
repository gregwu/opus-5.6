"""Step 1/2 analysis: Double RSI defaults per ticker/per half/per level/per group.
Usage: python3 step12.py
"""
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

def summarize(tr, label):
    if len(tr) == 0:
        return f"{label:28s} n=0"
    return (f"{label:28s} n={len(tr):5d} mean={100*tr['net'].mean():+.3f}% "
            f"t={tstat(tr['net']):+.2f} win={100*(tr['net']>0).mean():.0f}%")

def half_row(tr, name):
    out = []
    for hname, (s, e) in [("H1", H1), ("H2", H2)]:
        sub = tr[(tr["entry_ts"] >= s) & (tr["entry_ts"] <= e)]
        out.append(summarize(sub, f"{name} {hname}"))
    return out

def main():
    # rebuild/refresh trades (engine caches bars; run_ticker re-runs signals)
    alltr = []
    for t in TICKERS:
        tr = run_ticker(t)
        alltr.append(tr)
    alltr = pd.concat(alltr, ignore_index=True)
    alltr.to_csv("ensembles/rsi_macd_div/work/double_rsi_defaults_trades.csv", index=False)
    alltr["group"] = alltr["ticker"].map(TK2G)
    print("=== STEP 1: Double RSI defaults (RSI14/50, cross/cross), all tickers ===")
    for line in half_row(alltr, "ALL"): print(line)
    print()
    print("per ticker:")
    for t in TICKERS:
        sub = alltr[alltr["ticker"] == t]
        for line in half_row(sub, t): print(line)
    print()
    print("=== STEP 2a: per %B level (buy_tf/sell_tf) ===")
    for k in sorted(alltr["level"].unique()):
        sub = alltr[alltr["level"] == k]
        print(f"level {k}: buy_tf={sub['buy_tf'].iloc[0]} sell_tf={sub['sell_tf'].iloc[0]}")
        for line in half_row(sub, f"L{k}"): print(line)
    print()
    print("=== STEP 2b: per buy timeframe ===")
    for btf in sorted(alltr["buy_tf"].unique()):
        sub = alltr[alltr["buy_tf"] == btf]
        for line in half_row(sub, f"buy_tf={btf}"): print(line)
    print()
    print("=== STEP 2c: per ticker group ===")
    for g in GROUPS:
        sub = alltr[alltr["group"] == g]
        for line in half_row(sub, f"group {g}"): print(line)
    print()
    print("=== SOXL check vs trial 37 (252 trades, t=1.40) ===")
    sox = alltr[alltr["ticker"] == "SOXL"]
    print(f"SOXL trades total={len(sox)} (entry_ts in practice+full data)")
    # trial 37 likely used the whole SOXL 30m series incl. pre-2024 data; show by entry year
    print(sox.groupby(sox["entry_ts"].dt.year).apply(lambda x: summarize(x, str(x.name)), include_groups=False).to_string() if len(sox) else "none")
    print()
    print("=== ALL tickers, entry year ===")
    print(alltr.groupby(alltr["entry_ts"].dt.year).apply(lambda x: summarize(x, str(x.name)), include_groups=False).to_string())

if __name__ == "__main__":
    main()