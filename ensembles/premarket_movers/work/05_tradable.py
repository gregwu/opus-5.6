"""05_tradable.py - Tradable backtest on the features proven to hold in both halves.

Uses step2_features.csv (correct PM volume ratio computation) plus daily labels.
Also computes tradable returns for PM range > 3% and PM vol > 200% MA20.

Rule: buy at 06:30 ET open (9:30 ET), sell at first close >= +5% or by 07:30 ET, 0.2% round-trip.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

print("Loading step2_features.csv...")
feat_df = pd.read_csv("/workspace/ensembles/premarket_movers/work/step2_features.csv")
feat_df["date"] = pd.to_datetime(feat_df["date"])
print(f"Loaded {len(feat_df)} ticker-days")
print(f"Gappers: {feat_df['is_gapper'].sum()} / {len(feat_df)} = {feat_df['is_gapper'].mean()*100:.1f}%")

# Now load minute data for tradable returns
import os
DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

print("Loading minute data for tradable returns...")
all_data = {}
for t in TICKERS:
    path = f"{DATA_DIR}/{t}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"])
    df.set_index("timestamp", inplace=True)
    df.index = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/Los_Angeles")
    df["pt_min"] = df.index.hour * 60 + df.index.minute
    all_data[t] = df

print(f"Loaded {len(all_data)} tickers")

# For each ticker-day in feat_df, compute the tradable return
print("Computing tradable returns...")
trade_rows = []

for _, row in feat_df.iterrows():
    t = row["ticker"]
    d = row["date"]
    g = row["group"]
    
    if t not in all_data:
        continue
    
    day_df = all_data[t]
    
    # Find 09:30 ET open (390 PT)
    open_bars = day_df[day_df["pt_min"] == 390]
    if len(open_bars) == 0:
        continue
    
    entry_price = open_bars["open"].iloc[0]
    if entry_price <= 0:
        continue
    
    # First hour: 390 to 449 PT (6:30 to 7:29)
    first_hour = day_df[(day_df["pt_min"] >= 390) & (day_df["pt_min"] < 450)]
    if len(first_hour) == 0:
        continue
    
    fh_max = first_hour["high"].max()
    
    # PM range
    pm_mask = (day_df["pt_min"] >= 60) & (day_df["pt_min"] < 390)
    pm = day_df[pm_mask]
    pm_range = row["pm_range"]  # from step2_features
    
    # PM vol ratio
    pm_vol_ratio = row["pm_vol_vs_ma20_pct"]  # this is already in % (e.g. 300 = 3x)
    
    # Tradable: buy at 09:30, sell at +5% or FH max, 0.2% round-trip
    if fh_max >= entry_price * 1.05:
        sell_price = entry_price * 1.05
        hit_5pct = True
    else:
        sell_price = fh_max
        hit_5pct = False
    
    net_ret = (sell_price / entry_price - 1) * 100 - 0.2
    
    trade_rows.append({
        "ticker": t, "group": g, "date": d,
        "pm_range": pm_range,
        "pm_vol_ratio_pct": pm_vol_ratio,  # e.g. 300 = 3x MA20
        "entry_price": entry_price,
        "exit_price": sell_price,
        "gross_return": (sell_price / entry_price - 1) * 100,
        "net_return": net_ret,
        "hit_5pct": hit_5pct,
        "fh_max": fh_max,
        "is_gapper": row["is_gapper"],
        "half": "half1" if d < pd.Timestamp("2025-07-01") else "half2",
    })

trades_df = pd.DataFrame(trade_rows)
print(f"Trade rows: {len(trades_df)}")
print(f"Half1: {len(trades_df[trades_df['half']=='half1'])}, Half2: {len(trades_df[trades_df['half']=='half2'])}")

# === Test each strategy ===
print("\n" + "="*60)
print("TESTING STRATEGIES")
print("="*60)

strategies = [
    ("pm_vol_gt200", "PM vol > 200% MA20 (vol_ratio_pct > 200)",
     lambda r: r["pm_vol_ratio_pct"] > 200),
    ("pm_vol_gt500", "PM vol > 500% MA20 (vol_ratio_pct > 500)",
     lambda r: r["pm_vol_ratio_pct"] > 500),
    ("pm_range_gt3", "PM range > 3%",
     lambda r: r["pm_range"] > 3.0),
    ("pm_range_gt5", "PM range > 5%",
     lambda r: r["pm_range"] > 5.0),
    ("pm_vol200_range3", "PM vol > 200% AND range > 3%",
     lambda r: (r["pm_vol_ratio_pct"] > 200) & (r["pm_range"] > 3.0)),
    ("pm_vol500_range3", "PM vol > 500% AND range > 3%",
     lambda r: (r["pm_vol_ratio_pct"] > 500) & (r["pm_range"] > 3.0)),
    ("pm_range_gt3_vol200", "PM range > 3% AND vol > 200% (reorder)",
     lambda r: (r["pm_range"] > 3.0) & (r["pm_vol_ratio_pct"] > 200)),
]

results = []

for strat_id, strat_name, fn in strategies:
    sig = trades_df[trades_df.apply(fn, axis=1)]
    base_non_sig = trades_df[~trades_df.apply(fn, axis=1)]
    
    if len(sig) == 0:
        print(f"\n{strat_id}: {strat_name} -> 0 signals")
        continue
    
    print(f"\n=== {strat_id}: {strat_name} ===")
    print(f"  Signal days: {len(sig)}/{len(trades_df)} = {len(sig)/len(trades_df)*100:.1f}%")
    print(f"  All days: avg_net={trades_df['net_return'].mean():.2f}%, hit5%={trades_df['hit_5pct'].mean()*100:.1f}%")
    print(f"  Signal: avg_net={sig['net_return'].mean():.2f}%, hit5%={sig['hit_5pct'].mean()*100:.1f}%")
    print(f"  Non-signal: avg_net={base_non_sig['net_return'].mean():.2f}%, hit5%={base_non_sig['hit_5pct'].mean()*100:.1f}%")
    
    if len(base_non_sig) > 1:
        t_stat, p_val = stats.ttest_ind(sig["net_return"].values, base_non_sig["net_return"].values)
        print(f"  t-stat (signal vs non-signal): {t_stat:.2f}, p={p_val:.4f}")
    
    for g in ["SOXL", "HighVol", "MegaCap", "All"]:
        if g == "All":
            gsub = sig
        else:
            gsub = sig[sig["group"] == g]
        
        if len(gsub) == 0:
            print(f"    {g}: 0 trades")
            continue
        
        for hlabel, half_mask in [
            ("Half 1 (2024-04..2025-06)", lambda d: d == "half1"),
            ("Half 2 (2025-07..2026-10)", lambda d: d == "half2"),
        ]:
            hsub = gsub[half_mask(gsub["half"])]
            if len(hsub) < 5:
                print(f"    {g}/{hlabel}: n={len(hsub)} (too few)")
                continue
            
            avg_ret = hsub["net_return"].mean()
            hit_rate = hsub["hit_5pct"].mean() * 100
            med_ret = hsub["net_return"].median()
            
            if len(hsub["net_return"]) > 1:
                t_stat, p_val = stats.ttest_1samp(hsub["net_return"].values, 0)
            else:
                t_stat, p_val = 0, 1
            
            print(f"    {g}/{hlabel}: n={len(hsub)}, avg_net={avg_ret:.2f}%, hit5%={hit_rate:.1f}%, "
                  f"median={med_ret:.2f}%, t={t_stat:.2f}")
    
    results.append({
        "strategy": strat_id, "name": strat_name,
        "total_trades": len(sig), "all_avg_net": sig["net_return"].mean(),
        "all_hit5pct": sig["hit_5pct"].mean() * 100,
    })

# === Per-ticker breakdown for the strongest signals ===
print("\n" + "="*60)
print("PER-TICKER BREAKDOWN (strongest signals)")
print("="*60)

for strat_id, strat_name, fn in strategies:
    sig = trades_df[trades_df.apply(fn, axis=1)]
    if len(sig) < 20:
        continue
    
    print(f"\n{strat_id}: {strat_name} (n={len(sig)})")
    
    by_ticker = sig.groupby(["ticker", "group", "date"]).agg(
        avg_net=("net_return", "mean"),
        hit_5pct=("hit_5pct", "mean"),
    ).reset_index()
    
    ticker_agg = by_ticker.groupby("ticker").agg(
        n=("avg_net", "count"),
        avg_net=("avg_net", "mean"),
        hit5pct=("hit_5pct", "mean"),
    ).sort_values("n", ascending=False)
    
    for t_name, row in ticker_agg.head(10).iterrows():
        tsub = by_ticker[by_ticker["ticker"] == t_name]
        h1_n = len(tsub[tsub["half"] == "half1"])
        h2_n = len(tsub[tsub["half"] == "half2"])
        print(f"  {t_name} ({row['n']} trades): avg_net={row['avg_net']:.2f}%, hit5%={row['hit5pct']*100:.1f}%, "
              f"H1={h1_n}, H2={h2_n}")

# === Save ===
trades_df.to_csv("/workspace/ensembles/premarket_movers/work/trades_all.csv", index=False)
print(f"\nSaved trades_all.csv ({len(trades_df)} rows)")