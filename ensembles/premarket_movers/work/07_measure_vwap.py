"""
07_measure_vwap.py - Step 7: VWAP features.
- Pre-market VWAP distance from 04:00 ET
- VWAP reclaim  
- Prior-session VWAP (09:30-16:00 ET of previous day)
- 20-session low-anchored VWAP
Both halves, both group.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings("ignore")

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

# Load gapper days
gdf = pd.read_csv("ensembles/premarket_movers/work/gapper_days.csv")
gdf["date"] = pd.to_datetime(gdf["date"]).dt.tz_localize(None)

records = []

for t in TICKERS:
    path = f"{DATA_DIR}/{t}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    g = grp(t)
    
    # Compute all metadata once per ticker
    pt_dt_idx = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/Los_Angeles")
    pt_dates_arr = np.array(pt_dt_idx.date)
    pt_mins_arr = np.array(pt_dt_idx.hour * 60 + pt_dt_idx.minute)
    et_dt_idx = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_dates_arr = np.array(et_dt_idx.date)
    et_mins_arr = np.array(et_dt_idx.hour * 60 + et_dt_idx.minute)
    
    # Assign metadata to df columns
    df["pt_date"] = pt_dates_arr
    df["pt_min"] = pt_mins_arr
    df["_et_mins"] = et_mins_arr
    
    # Group by Pacific date
    groups = df.groupby("pt_date")
    date_list = []
    for pd_name, day_df in groups:
        date_list.append((pd_name, day_df.copy()))
    
    date_list.sort(key=lambda x: x[0])
    
    for i, (pt_date, day_df) in enumerate(date_list):
        if len(day_df) < 20:
            continue
        
        dt = pd.Timestamp(pt_date)
        try:
            row = gdf[(gdf["ticker"]==t) & (gdf["date"].dt.normalize()==pd.Timestamp(str(dt.date())))]
            is_gapper = int(row["is_gapper"].iloc[0]) if len(row) > 0 else 0
        except:
            is_gapper = 0
        
        half = "half1" if dt < pd.Timestamp("2025-07-01") else "half2"
        
        # PM bars: 04:00 ET (240) to 09:30 ET (570)
        pm_mask = (day_df["_et_mins"] >= 240) & (day_df["_et_mins"] < 570)
        pm_bars = day_df[pm_mask]
        
        pm_vwap_dist = np.nan
        pm_vwap_reclaim = 0
        pm_volume = 0
        
        if len(pm_bars) > 0:
            tp = (pm_bars["high"] + pm_bars["low"] + pm_bars["close"]) / 3
            cum_tp_vol = (tp * pm_bars["volume"]).cumsum()
            cum_vol = pm_bars["volume"].cumsum()
            
            last_vwap = cum_tp_vol.iloc[-1] / cum_vol.iloc[-1] if cum_vol.iloc[-1] > 0 else np.nan
            last_price = pm_bars["close"].iloc[-1]
            pm_volume = pm_bars["volume"].sum()
            
            if last_vwap > 0:
                pm_vwap_dist = (last_price / last_vwap - 1) * 100
            
            # VWAP reclaim
            if len(pm_bars) >= 60:
                early_pm = pm_bars.iloc[:-60]
                late_pm = pm_bars.iloc[-60:]
                
                if len(early_pm) > 0:
                    early_tp = (early_pm["high"] + early_pm["low"] + early_pm["close"]) / 3
                    early_tp_vol = (early_tp * early_pm["volume"]).cumsum()
                    early_vol = early_pm["volume"].cumsum()
                    if early_vol.iloc[-1] > 0:
                        early_vwap = early_tp_vol.iloc[-1] / early_vol.iloc[-1]
                        late_close = late_pm["close"].iloc[-1]
                        late_open = late_pm["open"].iloc[0]
                        below_early = (early_pm["close"].values < early_vwap).any()
                        late_above = late_close > early_vwap and late_open < early_vwap
                        pm_vwap_reclaim = int(below_early and late_above)
        
        # Prior-session VWAP
        prior_vwap_dist = np.nan
        if i > 0:
            prev_date, prev_day_df = date_list[i-1]
            prev_rth_mask = (prev_day_df["_et_mins"] >= 570) & (prev_day_df["_et_mins"] < 960)
            prev_rth = prev_day_df[prev_rth_mask]
            
            if len(prev_rth) > 0:
                tp = (prev_rth["high"] + prev_rth["low"] + prev_rth["close"]) / 3
                cum_tp_vol = (tp * prev_rth["volume"]).cumsum()
                cum_vol = prev_rth["volume"].cumsum()
                
                if cum_vol.iloc[-1] > 0:
                    prior_vwap_val = cum_tp_vol.iloc[-1] / cum_vol.iloc[-1]
                    rth_mask = (day_df["_et_mins"] >= 570) & (day_df["_et_mins"] < 960)
                    rth_bars = day_df[rth_mask]
                    if len(rth_bars) > 0:
                        open_price = rth_bars["open"].iloc[0]
                        if prior_vwap_val > 0:
                            prior_vwap_dist = (open_price / prior_vwap_val - 1) * 100
        
        # 20-session low-anchored VWAP
        vwap_dist_from_low = np.nan
        if i >= 20:
            # Find the lowest low in the previous 20 sessions
            min_low = float('inf')
            anchor_idx = -1
            for j in range(i - 20, i):
                _, prev_day_df = date_list[j]
                prev_rth_mask = (prev_day_df["_et_mins"] >= 570) & (prev_day_df["_et_mins"] < 960)
                prev_rth = prev_day_df[prev_rth_mask]
                if len(prev_rth) > 0:
                    low_val = prev_rth["low"].min()
                    if low_val < min_low:
                        min_low = low_val
                        anchor_idx = j
            
            if anchor_idx >= 0:
                all_tp_vol = 0.0
                all_vol = 0
                
                # Anchor day RTH
                _, anchor_day = date_list[anchor_idx]
                anchor_rth_mask = (anchor_day["_et_mins"] >= 570) & (anchor_day["_et_mins"] < 960)
                anchor_rth = anchor_day[anchor_rth_mask]
                if len(anchor_rth) > 0:
                    tp = (anchor_rth["high"] + anchor_rth["low"] + anchor_rth["close"]) / 3
                    all_tp_vol += (tp * anchor_rth["volume"]).sum()
                    all_vol += anchor_rth["volume"].sum()
                
                # Sessions between anchor and today
                for j in range(anchor_idx + 1, i):
                    _, prev_day_df = date_list[j]
                    prev_rth_mask = (prev_day_df["_et_mins"] >= 570) & (prev_day_df["_et_mins"] < 960)
                    prev_rth = prev_day_df[prev_rth_mask]
                    if len(prev_rth) > 0:
                        tp = (prev_rth["high"] + prev_rth["low"] + prev_rth["close"]) / 3
                        all_tp_vol += (tp * prev_rth["volume"]).sum()
                        all_vol += prev_rth["volume"].sum()
                
                # Today's PM bars
                if len(pm_bars) > 0:
                    tp = (pm_bars["high"] + pm_bars["low"] + pm_bars["close"]) / 3
                    all_tp_vol += (tp * pm_bars["volume"]).sum()
                    all_vol += pm_bars["volume"].sum()
                
                if all_vol > 0:
                    low_anchor_vwap = all_tp_vol / all_vol
                    # Distance from low-anchor VWAP using prior day close
                    if i > 0:
                        _, prev_day_df = date_list[i-1]
                        prev_rth_mask = (prev_day_df["_et_mins"] >= 570) & (prev_day_df["_et_mins"] < 960)
                        prev_rth = prev_day_df[prev_rth_mask]
                        if len(prev_rth) > 0:
                            prior_close = prev_rth["close"].iloc[-1]
                            if low_anchor_vwap > 0:
                                vwap_dist_from_low = (prior_close / low_anchor_vwap - 1) * 100
        
        records.append({
            "ticker": t, "group": g, "date": str(dt.date()),
            "pm_vwap_dist": pm_vwap_dist,
            "pm_vwap_reclaim": pm_vwap_reclaim,
            "pm_volume": pm_volume,
            "prior_vwap_dist": prior_vwap_dist,
            "vwap_dist_from_low": vwap_dist_from_low,
            "is_gapper": is_gapper,
            "half": half,
        })

feat = pd.DataFrame(records)
print(f"Records: {len(feat)}")
print(f"Gappers: {feat['is_gapper'].sum()}")
print(f"PM VWAP dist not NaN: {feat['pm_vwap_dist'].notna().sum()}")
print(f"Prior VWAP dist not NaN: {feat['prior_vwap_dist'].notna().sum()}")
print(f"Low-anchor VWAP dist not NaN: {feat['vwap_dist_from_low'].notna().sum()}")

feat.to_csv("ensembles/premarket_movers/work/step7_vwap_features.csv", index=False)

# === BUCKET ANALYSIS ===
print("\n" + "="*80)
print("STEP 7: VWAP BUCKET ANALYSIS")
print("="*80)

def bucket_analysis(df, col, buckets):
    if col not in df.columns:
        return []
    sub_with_col = df.dropna(subset=[col])
    if len(sub_with_col) < 50:
        return []
    results = []
    overall_rate = df["is_gapper"].mean()
    for lo, hi in buckets:
        if lo is None:
            mask = sub_with_col[col] < hi
            label = f"< {hi}"
        elif hi is None:
            mask = sub_with_col[col] >= lo
            label = f">= {lo}"
        else:
            mask = (sub_with_col[col] >= lo) & (sub_with_col[col] < hi)
            label = f"[{lo},{hi})"
        cnt = int(mask.sum())
        if cnt < 20:
            continue
        bucket_rate = sub_with_col.loc[mask, "is_gapper"].mean() * 100
        p = overall_rate
        se = np.sqrt(p * (1-p) / cnt) if cnt > 0 else 0.01
        z = (bucket_rate/100 - p) / se if se > 0 else 0
        results.append((label, bucket_rate, cnt, z))
    return results

for g in ["SOXL", "HighVol", "MegaCap", "All"]:
    for h in ["half1", "half2"]:
        if g == "All":
            sub = feat
        else:
            sub = feat[(feat["group"]==g) & (feat["half"]==h)]
        if len(sub) < 50:
            continue
        base_rate = sub["is_gapper"].mean() * 100
        print(f"\n--- {g}/{h}: {len(sub)} days, base={base_rate:.1f}% ---")
        
        for col_name, col_label, bucket_defs in [
            ("pm_vwap_dist", "PM VWAP dist (%)", [(-3,0), (0,1), (1,3), (3,None)]),
            ("prior_vwap_dist", "Prior VWAP dist (%)", [(-3,0), (0,1), (1,3), (3,None)]),
            ("vwap_dist_from_low", "Low-anchor VWAP (%)", [(-10,-5), (-5,-2), (-2,0), (0,2), (2,5), (5,None)]),
        ]:
            valid_n = sub[col_name].notna().sum()
            if valid_n < 50:
                print(f"  {col_label}: only {valid_n} non-NaN, skipping")
                continue
            results = bucket_analysis(sub, col_name, bucket_defs)
            print(f"\n  {col_label} (n_valid={valid_n}):")
            for label, rate, n, z in results:
                flag = " **ELEVATED **" if rate > base_rate * 1.3 and z > 1.5 else ""
                print(f"    {label}: {rate:.1f}% (n={n}, z={z:.2f}){flag}")
        
        # Reclaim
        reclaim_cnt = (sub["pm_vwap_reclaim"] == 1).sum()
        reclaim_gappers = sub[sub["pm_vwap_reclaim"] == 1]["is_gapper"].sum()
        no_reclaim_cnt = (sub["pm_vwap_reclaim"] == 0).sum()
        no_reclaim_gappers = sub[sub["pm_vwap_reclaim"] == 0]["is_gapper"].sum()
        reclaim_rate = reclaim_gappers / reclaim_cnt * 100 if reclaim_cnt > 0 else 0
        no_reclaim_rate = no_reclaim_gappers / no_reclaim_cnt * 100 if no_reclaim_cnt > 0 else 0
        print(f"\n  Reclaim: reclaim={reclaim_cnt} ({reclaim_rate:.1f}%), no_reclaim={no_reclaim_cnt} ({no_reclaim_rate:.1f}%), base={base_rate:.1f}%")

print("\nDone.")