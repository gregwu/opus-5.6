"""02b_half_analysis.py - Check Step 2 patterns in BOTH halves."""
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
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"], usecols=["timestamp","open","high","low","close","volume"])
    d.set_index("timestamp", inplace=True)
    d.sort_index(inplace=True)
    
    ny_tz = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = pd.Series(np.asarray(ny_tz.hour * 60 + ny_tz.minute), index=d.index)
    
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = d[valid_mask].copy()
    d_valid["_ny_date"] = ny_tz[valid_mask].date
    d_valid["_et"] = et_mins[valid_mask].values
    
    groups = d_valid.groupby("_ny_date")
    pm_vol_history = []
    
    for ny_date, grp_df in groups:
        if len(grp_df) < 30: continue
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt < pd.Timestamp("2024-04-01") or ny_dt >= pd.Timestamp("2026-11-01"): continue
        
        half = "half1" if ny_dt < pd.Timestamp("2025-07-01") else "half2"
        
        pm = grp_df[grp_df["_et"] < 570]
        if len(pm) < 5: continue
        
        open_price = grp_df.loc[grp_df["_et"] == 570, "open"].iloc[0] if (grp_df["_et"] == 570).sum() > 0 else grp_df["open"].iloc[0]
        if open_price <= 0: continue
        
        pm_volume = int(pm["volume"].sum())
        pm_high = pm["high"].max()
        pm_low = pm["low"].min()
        pm_range = (pm_high - pm_low) / pm_low * 100 if pm_low > 0 else 0
        pm_close = pm["close"].iloc[-1]
        pm_loc = (pm_close - pm_low) / (pm_high - pm_low) * 100 if (pm_high > pm_low) else 50
        
        prior_pm_vols = []
        for prev_vol_date, prev_vol in pm_vol_history:
            if prev_vol_date < ny_dt and (ny_dt - prev_vol_date).days <= 30:
                prior_pm_vols.append(prev_vol)
        
        pm_vol_ma20 = np.mean(prior_pm_vols) if prior_pm_vols else 0
        pm_vol_vs_ma = pm_volume / pm_vol_ma20 * 100 if pm_vol_ma20 > 0 else 0
        
        fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] < 630)]
        pct_move = (fh["high"].max() - open_price) / open_price * 100 if len(fh) > 0 else 0
        
        results.append({
            "date": str(ny_dt), "half": half, "is_gapper": pct_move >= 5.0,
            "pm_vol_vs_ma20_pct": pm_vol_vs_ma,
            "pm_range": pm_range,
            "pm_loc": pm_loc,
            "group": grp(ticker),
            "pm_volume": pm_volume,
        })
        
        pm_vol_history.append((ny_dt, pm_volume))

feat_df = pd.DataFrame(results)

print("=== STEP 2: BOTH HALVES ===\n")

# PM volume buckets
print("PM volume vs MA20:")
for bucket_min, bucket_max, label in [(0, 100, "<=MA20"), (100, 200, "100-200%"), (200, 500, "200-500%"), (500, 10000, ">500%")]:
    for half in ["half1", "half2"]:
        mask = (feat_df["pm_vol_vs_ma20_pct"] >= bucket_min) & (feat_df["pm_vol_vs_ma20_pct"] < bucket_max) & (feat_df["half"] == half)
        sub = feat_df[mask]
        if len(sub) < 30: continue
        gr = sub["is_gapper"].sum() / len(sub) * 100
        print(f"  {half} {label}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}%")

print("\nPM range:")
for bucket_min, bucket_max, label in [(0, 2, "<2%"), (2, 5, "2-5%"), (5, 10, "5-10%"), (10, 500, ">10%")]:
    for half in ["half1", "half2"]:
        mask = (feat_df["pm_range"] >= bucket_min) & (feat_df["pm_range"] < bucket_max) & (feat_df["half"] == half)
        sub = feat_df[mask]
        if len(sub) < 30: continue
        gr = sub["is_gapper"].sum() / len(sub) * 100
        print(f"  {half} {label}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}%")

print("\nPM location:")
for bucket_min, bucket_max, label in [(0, 20, "bottom 20%"), (20, 40, "20-40%"), (40, 60, "40-60%"), (60, 80, "60-80%"), (80, 101, "top 20%")]:
    for half in ["half1", "half2"]:
        mask = (feat_df["pm_loc"] >= bucket_min) & (feat_df["pm_loc"] < bucket_max) & (feat_df["half"] == half)
        sub = feat_df[mask]
        if len(sub) < 30: continue
        gr = sub["is_gapper"].sum() / len(sub) * 100
        print(f"  {half} {label}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}%")