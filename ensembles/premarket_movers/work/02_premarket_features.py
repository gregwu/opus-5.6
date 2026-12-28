"""
02_premarket_features.py - Step 2: PM volume vs 20-day avg, PM range, price location.
Vectorized buckets via np.select.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

gdf = pd.read_csv("/workspace/ensembles/premarket_movers/work/gapper_days.csv")
print(f"Loaded {len(gdf)} ticker-days from Step 1")

start = pd.Timestamp.now()
all_dfs = []

for ticker in TICKERS:
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", 
                    parse_dates=["timestamp"], 
                    usecols=["timestamp","open","high","low","close","volume"])
    d = d.set_index("timestamp").sort_index()
    
    utc_idx = pd.DatetimeIndex(d.index).tz_localize("UTC")
    et_idx = utc_idx.tz_convert("America/New_York")
    et_mins = et_idx.hour * 60 + et_idx.minute
    
    valid = (et_mins >= 240) & (et_mins < 960)
    d2 = d[valid].copy()
    d2["_date"] = et_idx[valid].date
    d2["_et"] = et_mins.values[valid]
    
    pm = d2[d2["_et"] < 570].copy()
    if len(pm) == 0:
        continue
    
    pm_stats = pm.groupby("_date").agg(
        pm_volume=("volume", "sum"),
        pm_high=("high", "max"),
        pm_low=("low", "min"),
        pm_close=("close", "last")
    ).reset_index()
    
    pm_stats["pm_range"] = (pm_stats["pm_high"] - pm_stats["pm_low"]) / pm_stats["pm_low"] * 100
    pm_stats["pm_loc"] = (pm_stats["pm_close"] - pm_stats["pm_low"]) / (pm_stats["pm_high"] - pm_stats["pm_low"]) * 100
    
    pm_stats = pm_stats.sort_values("_date").reset_index(drop=True)
    pm_stats["avg_pm_vol_20d"] = pm_stats["pm_volume"].rolling(20, min_periods=3).mean()
    
    tg = gdf[gdf["ticker"] == ticker][["date", "is_gapper"]].copy()
    tg["_date"] = pd.to_datetime(tg["date"]).dt.date
    
    m = tg.merge(pm_stats, left_on="_date", right_on="_date", how="left")
    m["ticker"] = ticker
    
    mask = m["avg_pm_vol_20d"].notna() & (m["avg_pm_vol_20d"] > 0) & m["pm_volume"].notna()
    m["pm_vol_ratio"] = np.where(mask, m["pm_volume"] / m["avg_pm_vol_20d"], np.nan)
    
    all_dfs.append(m)

rdf = pd.concat(all_dfs, ignore_index=True)
rdf["half"] = np.where(pd.to_datetime(rdf["date"]) < pd.Timestamp("2025-07-01"), "half1", "half2")

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

rdf["group"] = rdf["ticker"].map(grp)
elapsed = (pd.Timestamp.now() - start).total_seconds()
print(f"Built dataframe: {len(rdf)} rows in {elapsed:.1f}s")

# === PM Volume Ratio Buckets ===
print("\n=== PM Volume Ratio Buckets ===")
vol_col = rdf["pm_vol_ratio"]

conds_vol = [
    (vol_col >= 0.5) & (vol_col < 1.0),
    (vol_col >= 1.0) & (vol_col < 2.0),
    (vol_col >= 2.0) & (vol_col < 3.0),
    (vol_col >= 3.0) & (vol_col < 5.0),
    (vol_col >= 5.0),
]
ch_vol = ["0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x"]
rdf["vol_bkt"] = np.select(conds_vol, ch_vol, default="other")

# Count NAs
na_vol = vol_col.isna().sum()
print(f"\n  NA count: {na_vol}")

def report_vol(label_filter=""):
    filter_expr = "half" if label_filter else None
    sub = rdf
    if label_filter:
        sub = rdf[sub["half"] == label_filter]
    
    print(f"\n  {label_filter or 'All days'}:")
    for bkt in ["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x","other"]:
        if label_filter:
            row = sub[(sub["vol_bkt"] == bkt) | (sub["vol_bkt"].isna() and bkt == "other") & (sub["vol_bkt"].isna())]
        else:
            if bkt == "other":
                row = sub[sub["vol_bkt"] == "other"]
            else:
                row = sub[sub["vol_bkt"] == bkt]
        
        # Simplify: just iterate
        if bkt == "other":
            row = sub[~sub["vol_bkt"].isin(["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x"])]
        else:
            row = sub[sub["vol_bkt"] == bkt]
        
        if len(row) > 0:
            print(f"    {bkt:12s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

# Use a simpler approach - manual iteration
print("\nAll days:")
for bkt in ["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x","other"]:
    if bkt == "other":
        mask = ~rdf["vol_bkt"].isin(["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x"])
    else:
        mask = rdf["vol_bkt"] == bkt
    row = rdf[mask]
    if len(row) > 0:
        print(f"  {bkt:12s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

print("\nHalf 1:")
for bkt in ["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x","other"]:
    if bkt == "other":
        mask = ~rdf["vol_bkt"].isin(["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x"])
    else:
        mask = rdf["vol_bkt"] == bkt
    row = rdf[mask & (rdf["half"] == "half1")]
    if len(row) > 0:
        print(f"  {bkt:12s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

print("\nHalf 2:")
for bkt in ["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x","other"]:
    if bkt == "other":
        mask = ~rdf["vol_bkt"].isin(["<0.5x","0.5-1.0x","1.0-2.0x","2.0-3.0x","3.0-5.0x",">5.0x"])
    else:
        mask = rdf["vol_bkt"] == bkt
    row = rdf[mask & (rdf["half"] == "half2")]
    if len(row) > 0:
        print(f"  {bkt:12s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

# === PM Range Buckets ===
print("\n=== PM Range Buckets ===")
rng_col = rdf["pm_range"]

conds_rng = [
    (rng_col >= 1) & (rng_col < 2),
    (rng_col >= 2) & (rng_col < 3),
    (rng_col >= 3) & (rng_col < 5),
    (rng_col >= 5),
]
ch_rng = ["1-2%","2-3%","3-5%",">5%"]
rdf["rng_bkt"] = np.select(conds_rng, ch_rng, default="other")

print("\nAll days:")
for bkt in ["<1%","1-2%","2-3%","3-5%",">5%", "other"]:
    if bkt == "other":
        mask = rdf["rng_bkt"] == "other"
    else:
        mask = rdf["rng_bkt"] == bkt
    row = rdf[mask]
    if len(row) > 0:
        print(f"  {bkt:8s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

print("\nHalf 1:")
for bkt in ["<1%","1-2%","2-3%","3-5%",">5%", "other"]:
    if bkt == "other":
        mask = rdf["rng_bkt"] == "other"
    else:
        mask = rdf["rng_bkt"] == bkt
    row = rdf[mask & (rdf["half"] == "half1")]
    if len(row) > 0:
        print(f"  {bkt:8s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

print("\nHalf 2:")
for bkt in ["<1%","1-2%","2-3%","3-5%",">5%", "other"]:
    if bkt == "other":
        mask = rdf["rng_bkt"] == "other"
    else:
        mask = rdf["rng_bkt"] == bkt
    row = rdf[mask & (rdf["half"] == "half2")]
    if len(row) > 0:
        print(f"  {bkt:8s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

# === PM Location Buckets ===
print("\n=== PM Location Buckets ===")
loc_col = rdf["pm_loc"]

conds_loc = [
    (loc_col >= 20) & (loc_col < 40),
    (loc_col >= 40) & (loc_col < 60),
    (loc_col >= 60) & (loc_col < 80),
    (loc_col >= 80),
]
ch_loc = ["20-40th%","40-60th%","60-80th%",">80th%"]
rdf["loc_bkt"] = np.select(conds_loc, ch_loc, default="other")

print("\nAll days:")
for bkt in ["<20th%","20-40th%","40-60th%","60-80th%",">80th%", "other"]:
    if bkt == "other":
        mask = rdf["loc_bkt"] == "other"
    else:
        mask = rdf["loc_bkt"] == bkt
    row = rdf[mask]
    if len(row) > 0:
        print(f"  {bkt:8s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

print("\nHalf 1:")
for bkt in ["<20th%","20-40th%","40-60th%","60-80th%",">80th%", "other"]:
    if bkt == "other":
        mask = rdf["loc_bkt"] == "other"
    else:
        mask = rdf["loc_bkt"] == bkt
    row = rdf[mask & (rdf["half"] == "half1")]
    if len(row) > 0:
        print(f"  {bkt:8s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

print("\nHalf 2:")
for bkt in ["<20th%","20-40th%","40-60th%","60-80th%",">80th%", "other"]:
    if bkt == "other":
        mask = rdf["loc_bkt"] == "other"
    else:
        mask = rdf["loc_bkt"] == bkt
    row = rdf[mask & (rdf["half"] == "half2")]
    if len(row) > 0:
        print(f"  {bkt:8s}: n={len(row):6d}, gappers={row['is_gapper'].sum():4d}, rate={row['is_gapper'].mean()*100:.1f}%")

# === Gappers vs Non-Gappers Stats ===
print("\n=== PM Stats: Gappers vs Non-Gappers ===")
for col in ["pm_volume", "avg_pm_vol_20d", "pm_vol_ratio"]:
    g = rdf[rdf["is_gapper"]][col].dropna()
    ng = rdf[~rdf["is_gapper"]][col].dropna()
    if len(g) > 0 and len(ng) > 0:
        print(f"  {col}: gapper mean={g.mean():.1f}, non-gapper mean={ng.mean():.1f}, median g={g.median():.1f}, median ng={ng.median():.1f}")

# === Combined: PM vol > 2x AND PM range > 3% ===
print("\n=== Combined: PM vol > 2x AND PM range > 3% ===")
for half in ["half1", "half2"]:
    sub = rdf[(rdf["half"] == half) & (rdf["pm_vol_ratio"].notna()) & 
              (rdf["pm_range"].notna()) & (rdf["pm_vol_ratio"] > 2.0) & (rdf["pm_range"] > 3.0)]
    if len(sub) > 0:
        print(f"  {half}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")
    else:
        print(f"  {half}: no data")

# === PM vol > 2x by group ===
print("\n=== PM vol > 2x by group ===")
for half in ["half1", "half2"]:
    print(f"\n  {half}:")
    for g in ["SOXL", "HighVol", "MegaCap"]:
        sub = rdf[(rdf["half"] == half) & (rdf["group"] == g) & 
                  (rdf["pm_vol_ratio"].notna()) & (rdf["pm_vol_ratio"] > 2.0)]
        if len(sub) > 0:
            print(f"    {g}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")
        else:
            print(f"    {g}: n=0")

# Save
rdf.to_csv("/workspace/ensembles/premarket_movers/work/step2_premarket_features.csv", index=False)
print(f"\nSaved {len(rdf)} rows in {(pd.Timestamp.now()-start).total_seconds():.1f}s")