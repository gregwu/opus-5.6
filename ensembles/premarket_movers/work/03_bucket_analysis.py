"""
03_bucket_analysis.py - Proper bucket analysis.
Reads all_features.csv, does bucket analysis for each feature.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

# Load features
feat_df = pd.read_csv("/workspace/ensembles/premarket_movers/work/all_features.csv")
feat_df["date"] = pd.to_datetime(feat_df["date"])
feat_df["half"] = feat_df["date"].apply(lambda d: "half1" if d < pd.Timestamp("2025-07-01") else "half2")

print(f"Total ticker-days: {len(feat_df)}")
print(f"Gappers: {feat_df['is_gapper'].sum()}")
print(f"Base rate: {feat_df['is_gapper'].mean()*100:.1f}%")

# === Bucket analysis for key features ===
bucket_features = {
    "gap_pct": [(-10,-2), (-2,0), (0,1), (1,3), (3,5), (5,None)],
    "pm_vs_vwap": [(-5,0), (0,1), (1,2), (2,4), (4,None)],
    "rsi_1h": [(0,40), (40,50), (50,60), (60,70), (70,None)],
    "bb_1h": [(None,0), (0,0.2), (0.2,0.4), (0.4,0.6), (0.6,0.8), (0.8,1), (1,None)],
    "vs_1h": [(0,1), (1,2), (2,4), (4,None)],
    "dist_20d_high": [(-50,-20), (-20,-10), (-10,-5), (-5,0), (0,None)],
    "prev_rvol": [(0,1), (1,1.5), (1.5,2), (2,None)],
}

print("\n=== BUCKET ANALYSIS ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    print(f"\n--- {g} ---")
    for h in ["half1", "half2"]:
        sub = feat_df[(feat_df["group"]==g) & (feat_df["half"]==h)]
        if len(sub) < 20:
            continue
        base_rate = sub["is_gapper"].sum() / len(sub) * 100
        
        for feat, buckets in bucket_features.items():
            if feat not in sub.columns:
                continue
            
            results = []
            for lo, hi in buckets:
                if lo is None:
                    mask = sub[feat] < hi
                elif hi is None:
                    mask = sub[feat] >= lo
                else:
                    mask = (sub[feat] >= lo) & (sub[feat] < hi)
                
                cnt = int(mask.sum())
                if cnt < 5:
                    continue
                
                p = base_rate / 100
                n = cnt
                se = np.sqrt(p * (1-p) / n) if n > 0 else 0.01
                obs_rate = sub.loc[mask, "is_gapper"].mean() * 100 if cnt > 0 else 0
                z = (obs_rate/100 - p) / se if se > 0 else 0
                
                results.append((cnt, obs_rate, z))
            
            if results:
                print(f"\n  {h}: base_rate={base_rate:.1f}%")
                for i, (lo, hi) in enumerate(buckets):
                    if i < len(results):
                        cnt, rate, z = results[i]
                        marker = " **" if rate > base_rate * 1.5 and cnt >= 20 else ""
                        label = f"[{lo},{hi})" if hi is not None else f"[{lo},inf)"
                        print(f"    {feat}{label}: {cnt} days, {rate:.1f}% (z={z:.2f}){marker}")

# === Combined feature analysis ===
print("\n\n=== COMBINED FEATURES ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    for h in ["half1", "half2"]:
        sub = feat_df[(feat_df["group"]==g) & (feat_df["half"]==h)]
        if len(sub) < 20:
            continue
        base_rate = sub["is_gapper"].sum() / len(sub) * 100
        
        combos = {
            "pm_vwap>1%&rsi1h>55": (sub["pm_vs_vwap"] > 1) & (sub["rsi_1h"] > 55),
            "pm_vwap>1%&vs1h>2": (sub["pm_vs_vwap"] > 1) & (sub["vs_1h"] > 2),
            "rsi1h>60&bb1h>0.6": (sub["rsi_1h"] > 60) & (sub["bb_1h"] > 0.6),
            "dist_20d<-10%": sub["dist_20d_high"] < -10,
            "pm_vwap>1%&dist20d<-10": (sub["pm_vs_vwap"] > 1) & (sub["dist_20d_high"] < -10),
            "vs1h>2&dist20d<-10": (sub["vs_1h"] > 2) & (sub["dist_20d_high"] < -10),
        }
        
        for label, mask in combos.items():
            cnt = int(mask.sum())
            if cnt < 10:
                continue
            rate = sub.loc[mask, "is_gapper"].mean() * 100
            se = np.sqrt(base_rate/100 * (1-base_rate/100) / cnt) if cnt > 0 else 0.01
            z = (rate/100 - base_rate/100) / se if se > 0 else 0
            marker = "**" if rate > base_rate * 1.5 and cnt >= 20 else ""
            print(f"  {g}/{h}: {label}: {cnt} days, {rate:.1f}% (z={z:.2f}, base={base_rate:.1f}%){marker}")

# === VWAP RECLAIM ANALYSIS ===
print("\n\n=== VWAP RECLAIM ANALYSIS ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    for h in ["half1", "half2"]:
        sub = feat_df[(feat_df["group"]==g) & (feat_df["half"]==h)]
        base_rate = sub["is_gapper"].sum() / len(sub) * 100
        reclaim = sub[sub["reclaim"] == 1]
        no_reclaim = sub[sub["reclaim"] == 0]
        r_rate = reclaim["is_gapper"].mean() * 100 if len(reclaim) > 0 else 0
        nr_rate = no_reclaim["is_gapper"].mean() * 100 if len(no_reclaim) > 0 else 0
        print(f"  {g}/{h}: reclaim={len(reclaim)} days, {r_rate:.1f}% | no_reclaim={len(no_reclaim)} days, {nr_rate:.1f}% (base={base_rate:.1f}%)")

# === PRE-MARKET VOLUME PATTERNS (FIXED) ===
print("\n\n=== PRE-MARKET VOLUME PATTERNS ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    for h in ["half1", "half2"]:
        sub = feat_df[(feat_df["group"]==g) & (feat_df["half"]==h)]
        if len(sub) < 20:
            continue
        base_rate = sub["is_gapper"].sum() / len(sub) * 100
        
        vol_buckets = [(0, 50000), (50000, 200000), (200000, 500000), (500000, 2000000), (2000000, 10000000), (10000000, np.inf)]
        for lo, hi in vol_buckets:
            mask = (sub["pm_volume"] >= lo) & (sub["pm_volume"] < hi)
            cnt = int(mask.sum())
            if cnt < 5:
                continue
            rate = sub.loc[mask, "is_gapper"].mean() * 100
            se = np.sqrt(base_rate/100 * (1-base_rate/100) / cnt) if cnt > 0 else 0.01
            z = (rate/100 - base_rate/100) / se if se > 0 else 0
            flag = "**" if rate > base_rate * 2 and cnt >= 20 else ""
            print(f"  {g}/{h}: vol [{lo/1e6:.1f}M,{hi/1e6:.1f}M): {cnt} days, {rate:.1f}% (z={z:.2f}){flag}")

# === PRE-MARKET RANGE AND LOCATION ===
print("\n\n=== PRE-MARKET RANGE AND LOCATION ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    for h in ["half1", "half2"]:
        sub = feat_df[(feat_df["group"]==g) & (feat_df["half"]==h)]
        if len(sub) < 20:
            continue
        base_rate = sub["is_gapper"].sum() / len(sub) * 100
        
        for lo, hi in [(0, 2), (2, 5), (5, 10), (10, 20), (20, np.inf)]:
            mask = (sub["pm_range"] >= lo) & (sub["pm_range"] < hi)
            cnt = int(mask.sum())
            if cnt < 5:
                continue
            rate = sub.loc[mask, "is_gapper"].mean() * 100
            se = np.sqrt(base_rate/100 * (1-base_rate/100) / cnt) if cnt > 0 else 0.01
            z = (rate/100 - base_rate/100) / se if se > 0 else 0
            flag = "**" if rate > base_rate * 2 and cnt >= 20 else ""
            print(f"  {g}/{h}: range [{lo},{hi}): {cnt} days, {rate:.1f}% (z={z:.2f}){flag}")
        
        for lo, hi in [(0, 25), (25, 50), (50, 75), (75, 90), (90, np.inf)]:
            mask = (sub["pm_loc"] >= lo) & (sub["pm_loc"] < hi)
            cnt = int(mask.sum())
            if cnt < 5:
                continue
            rate = sub.loc[mask, "is_gapper"].mean() * 100
            se = np.sqrt(base_rate/100 * (1-base_rate/100) / cnt) if cnt > 0 else 0.01
            z = (rate/100 - base_rate/100) / se if se > 0 else 0
            flag = "**" if rate > base_rate * 2 and cnt >= 20 else ""
            print(f"  {g}/{h}: loc [{lo},{hi}): {cnt} days, {rate:.1f}% (z={z:.2f}){flag}")