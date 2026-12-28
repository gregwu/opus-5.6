"""
02_measure_features.py - Step 2: Pre-market volume vs 20-day avg; PM range; PM location.
Measures features known by 06:30 PT for ALL ticker-days.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

results = []

for ticker in TICKERS:
    print(f"Processing {ticker}...", flush=True)
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"], usecols=["timestamp","open","high","low","close","volume"])
    d.set_index("timestamp", inplace=True)
    d.sort_index(inplace=True)
    
    ny_tz = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = pd.Series(np.asarray(ny_tz.hour * 60 + ny_tz.minute), index=d.index)
    
    # Valid bars: 04:00-16:00 ET
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = d[valid_mask].copy()
    d_valid["_ny_date"] = ny_tz[valid_mask].date
    d_valid["_et"] = et_mins[valid_mask].values
    
    groups = d_valid.groupby("_ny_date")
    
    # We need to track prior-day PM volume to compute 20-day avg
    pm_vol_history = []  # list of (date, pm_volume)
    
    for ny_date, grp_df in groups:
        if len(grp_df) < 30:
            # Don't skip - may still have 09:30 open and +5% first-hour high
            pass
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue
        
        # PM bars: 04:00-09:29 ET (before RTH open at 570)
        pm = grp_df[grp_df["_et"] < 570]
        if len(pm) < 5:
            # PM features will be None; don't skip the day
            pass
        
        open_price = grp_df.loc[grp_df["_et"] == 570, "open"].iloc[0] if (grp_df["_et"] == 570).sum() > 0 else grp_df["open"].iloc[0]
        if open_price <= 0:
            continue
        
        # PM stats
        pm_volume = int(pm["volume"].sum()) if len(pm) > 0 else 0
        if len(pm) > 0:
            pm_high = pm["high"].max()
            pm_low = pm["low"].min()
            pm_range = (pm_high - pm_low) / pm_low * 100 if pm_low > 0 else 0
            pm_close = pm["close"].iloc[-1]
            pm_loc = (pm_close - pm_low) / (pm_high - pm_low) * 100 if (pm_high > pm_low) else 50
        else:
            pm_high = pm_low = pm_close = open_price
            pm_range = 0.0
            pm_loc = 50.0
        
        # PM volume vs 20-day average
        # Look at prior 20 trading days' PM volumes
        prior_pm_vols = []
        for prev_vol_date, prev_vol in pm_vol_history:
            if prev_vol_date < ny_dt and (ny_dt - prev_vol_date).days <= 30:
                prior_pm_vols.append(prev_vol)
        
        pm_vol_ma20 = np.mean(prior_pm_vols) if prior_pm_vols else 0
        pm_vol_vs_ma = pm_volume / pm_vol_ma20 * 100 if pm_vol_ma20 > 0 else 0
        
        # First-hour return from 09:30 open
        fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] < 630)]
        pct_move = (fh["high"].max() - open_price) / open_price * 100 if len(fh) > 0 else 0
        
        results.append({
            "ticker": ticker, "date": str(ny_dt), "group": grp(ticker),
            "is_gapper": pct_move >= 5.0,
            "pm_volume": pm_volume,
            "pm_vol_ma20": round(pm_vol_ma20, 0),
            "pm_vol_vs_ma20_pct": round(pm_vol_vs_ma, 1),
            "pm_range": round(pm_range, 2),
            "pm_close": round(pm_close, 2),
            "pm_loc": round(pm_loc, 1),  # 0=low, 100=high
            "pct_move": round(pct_move, 3),
        })
        
        pm_vol_history.append((ny_dt, pm_volume))
    
    print(f"  {ticker}: {len(results)} rows so far", flush=True)

feat_df = pd.DataFrame(results)
feat_df["half"] = feat_df["date"].apply(lambda d: "half1" if pd.Timestamp(d) < pd.Timestamp("2025-07-01") else "half2")
print(f"\nTotal rows: {len(feat_df)}")
print(f"Gappers: {feat_df['is_gapper'].sum()}")
print(f"Date range: {feat_df['date'].min()} - {feat_df['date'].max()}")
print(f"Average PM volume: {feat_df['pm_volume'].mean():,.0f}")
print(f"PM volume vs MA20 mean: {feat_df['pm_vol_vs_ma20_pct'].mean():.1f}%")
print(f"PM location mean: {feat_df['pm_loc'].mean():.1f}")

# Save
feat_df.to_csv("/workspace/ensembles/premarket_movers/work/step2_features.csv", index=False)

# === BUCKET ANALYSIS ===
print("\n=== BUCKET ANALYSIS: PM volume vs MA20 ===")
# Bucket: <50%, 50-100%, 100-200%, 200-500%, >500%
for bucket_min, bucket_max, label in [(0, 50, "<50%"), (50, 100, "50-100%"), (100, 200, "100-200%"), (200, 500, "200-500%"), (500, 10000, ">500%")]:
    mask = (feat_df["pm_vol_vs_ma20_pct"] >= bucket_min) & (feat_df["pm_vol_vs_ma20_pct"] < bucket_max)
    sub = feat_df[mask]
    if len(sub) < 30:
        print(f"  {label} ({bucket_min}-{bucket_max}%): {len(sub)} ticker-days (skip)")
        continue
    gr = sub["is_gapper"].sum() / len(sub) * 100
    print(f"  {label}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}% (base 3%)")

print("\n=== BUCKET ANALYSIS: PM location (pm_loc) ===")
# Bucket: bottom 20%, 20-40%, 40-60%, 60-80%, top 20%
for bucket_min, bucket_max, label in [(0, 20, "bottom 20%"), (20, 40, "20-40%"), (40, 60, "40-60%"), (60, 80, "60-80%"), (80, 101, "top 20%")]:
    mask = (feat_df["pm_loc"] >= bucket_min) & (feat_df["pm_loc"] < bucket_max)
    sub = feat_df[mask]
    if len(sub) < 30:
        print(f"  {label}: {len(sub)} ticker-days (skip)")
        continue
    gr = sub["is_gapper"].sum() / len(sub) * 100
    print(f"  {label}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}% (base 3%)")

print("\n=== BUCKET ANALYSIS: PM range ===")
# Bucket by PM range percentile
p50 = feat_df["pm_range"].quantile(0.5)
p80 = feat_df["pm_range"].quantile(0.8)
for bucket_min, bucket_max, label in [(0, p50, "bottom 50% range"), (p50, p80, "50-80% range"), (p80, 10000, "top 20% range")]:
    mask = (feat_df["pm_range"] >= bucket_min) & (feat_df["pm_range"] < bucket_max)
    sub = feat_df[mask]
    if len(sub) < 30:
        print(f"  {label}: {len(sub)} ticker-days (skip)")
        continue
    gr = sub["is_gapper"].sum() / len(sub) * 100
    print(f"  {label}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}% (base 3%)")

print("\n=== BY GROUP ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    sub = feat_df[feat_df["group"] == g]
    print(f"\n{g}: {len(sub)} ticker-days, {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].sum()/len(sub)*100:.1f}%")
    for bucket_min, bucket_max, label in [(0, 100, "PM vol < MA20"), (100, 200, "PM vol 100-200% MA20"), (200, 5000, "PM vol >200% MA20")]:
        mask = sub["pm_vol_vs_ma20_pct"].between(bucket_min, bucket_max)
        s2 = sub[mask]
        if len(s2) < 10: continue
        gr2 = s2["is_gapper"].sum() / len(s2) * 100
        print(f"  {label}: {gr2:.1f}% ({len(s2)} ticker-days)")