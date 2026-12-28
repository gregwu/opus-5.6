"""
Step 2 clean: PM volume vs 20-day MA; PM range; PM location.
Uses ALL data from every ticker file (2022+ for AMD/MU/NVDA/SOXL).
No date filtering except the 2026-11-01 exam cutoff.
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
HIGH_VOL = ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in HIGH_VOL: return "HighVol"
    return "MegaCap"

results = []
pm_vol_history = {}  # ticker -> list of (date, pm_volume)

print("Reading data and computing PM features...", flush=True)

for ticker in TICKERS:
    path = f"{DATA_DIR}/{ticker}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"],
                     usecols=["timestamp","open","high","low","close","volume"])
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)

    # Convert to Eastern time (NY)
    ny = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = ny.hour * 60 + ny.minute

    # Only bars in the trading window: 04:00-16:00 ET (240-960)
    valid = (et_mins >= 240) & (et_mins < 960)
    d = df[valid].copy()
    d["_date"] = ny[valid].date
    d["_et"] = et_mins[valid].values

    groups = d.groupby("_date", sort=True)

    if ticker not in pm_vol_history:
        pm_vol_history[ticker] = []

    for ny_date, gdf in groups:
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue

        # PM bars: 04:00-09:29 ET (et 240-569)
        pm = gdf[gdf["_et"] < 570]
        # RTH open: 09:30 ET (et 570)
        rth_mask = gdf["_et"] == 570
        if rth_mask.sum() > 0:
            open_price = gdf.loc[rth_mask, "open"].iloc[0]
        else:
            # fallback: first bar of the day
            open_price = gdf["open"].iloc[0]
        if open_price <= 0:
            continue

        # First hour: 09:30-10:29 ET (570-629)
        fh = gdf[(gdf["_et"] >= 570) & (gdf["_et"] < 630)]
        is_gapper = len(fh) > 0 and (fh["high"].max() - open_price) / open_price >= 0.05

        # PM stats
        if len(pm) > 0:
            pm_vol = int(pm["volume"].sum())
            pm_h = pm["high"].max()
            pm_l = pm["low"].min()
            pm_c = pm["close"].iloc[-1]
            pm_range = (pm_h - pm_l) / pm_l * 100 if pm_l > 0 else 0.0
            pm_loc = (pm_c - pm_l) / (pm_h - pm_l) * 100 if (pm_h > pm_l) else 50.0
            zero_bars = int((pm["volume"] == 0).sum())
        else:
            pm_vol = 0; pm_range = 0.0; pm_loc = 50.0; zero_bars = 0

        # PM volume vs 20-day rolling MA of PM volume
        prev = pm_vol_history[ticker]
        prior = [v for _, v in prev if (ny_dt - _).days <= 20 and _ < ny_dt]
        ma20 = np.mean(prior) if prior else 0.0
        vol_ratio = pm_vol / ma20 * 100 if ma20 > 0 else 0.0

        half = "half1" if ny_dt < pd.Timestamp("2025-07-01") else "half2"

        results.append({
            "ticker": ticker, "date": ny_dt.date(), "group": grp(ticker),
            "half": half, "is_gapper": is_gapper, "pm_vol": pm_vol,
            "pm_vol_ma20": round(ma20, 1), "vol_ratio": round(vol_ratio, 1),
            "pm_range": round(pm_range, 2), "pm_loc": round(pm_loc, 1),
            "zero_vol_bars": zero_bars, "pm_bars": len(pm),
            "pm_close": pm_c, "pm_high": pm_h, "pm_low": pm_l,
        })

        pm_vol_history[ticker].append((ny_dt, pm_vol))

feat = pd.DataFrame(results)
feat["date"] = pd.to_datetime(feat["date"])
print(f"Total ticker-days: {len(feat)}")
print(f"Gappers: {feat['is_gapper'].sum()} ({feat['is_gapper'].mean()*100:.1f}%)")
print(f"Date range: {feat['date'].min()} - {feat['date'].max()}")
h1 = feat[feat["half"] == "half1"]; h2 = feat[feat["half"] == "half2"]
print(f"Half1: {len(h1)} days, {h1['is_gapper'].sum()} gappers ({h1['is_gapper'].mean()*100:.1f}%)")
print(f"Half2: {len(h2)} days, {h2['is_gapper'].sum()} gappers ({h2['is_gapper'].mean()*100:.1f}%)")

# === BUCKET: PM volume ratio ===
print("\n" + "="*80)
print("BUCKET: PM volume ratio (vs 20-day MA)")
print("="*80)
print(f"{'Bucket':<20} {'Half':>5} {'N':>6} {'Gappers':>8} {'Rate':>7} {'Base':>7} {'z':>6}")
print("-"*80)

buckets_vol = [(0, 50, "<50%"), (50, 100, "50-100%"), (100, 200, "100-200%"),
               (200, 500, "200-500%"), (500, 10000, ">500%")]
base1 = h1["is_gapper"].mean()
base2 = h2["is_gapper"].mean()

for lo, hi, label in buckets_vol:
    mask = (feat["vol_ratio"] >= lo) & (feat["vol_ratio"] < hi)
    sub = feat[mask]
    if len(sub) < 30:
        print(f"  {label}: {len(sub)} (skip <30)")
        continue
    for half_label, base in [("half1", base1), ("half2", base2)]:
        hs = sub[sub["half"] == half_label]
        n = len(hs)
        if n < 10:
            continue
        rate = hs["is_gapper"].mean() * 100
        se = np.sqrt(rate * (1 - rate) / n) if rate > 0 and rate < 1 else 0.001
        z = (rate - base) / se if se > 0 else 0
        print(f"  {label:<18} {half_label:>5} {n:>6} {hs['is_gapper'].sum():>8} {rate:>6.1f}% {base*100:>6.1f}% {z:>5.1f}")

# === BUCKET: PM range ===
print("\n" + "="*80)
print("BUCKET: PM range")
print("="*80)
print(f"{'Bucket':<20} {'Half':>5} {'N':>6} {'Gappers':>8} {'Rate':>7} {'Base':>7} {'z':>6}")
print("-"*80)

# Define meaningful PM range buckets
p33 = feat["pm_range"].quantile(1/3)
p66 = feat["pm_range"].quantile(2/3)
print(f"  PM range percentiles: p33={p33:.2f}%, p66={p66:.2f}%")

buckets_range = [(0, 1, "<1%"), (1, 2, "1-2%"), (2, 3, "2-3%"), (3, 5, "3-5%"), (5, 1000, ">5%")]
for lo, hi, label in buckets_range:
    mask = (feat["pm_range"] >= lo) & (feat["pm_range"] < hi)
    sub = feat[mask]
    if len(sub) < 30:
        print(f"  {label}: {len(sub)} (skip)")
        continue
    for half_label, base in [("half1", base1), ("half2", base2)]:
        hs = sub[sub["half"] == half_label]
        n = len(hs)
        if n < 10:
            continue
        rate = hs["is_gapper"].mean() * 100
        se = np.sqrt(rate * (1 - rate) / n) if rate > 0 and rate < 1 else 0.001
        z = (rate - base) / se if se > 0 else 0
        print(f"  {label:<18} {half_label:>5} {n:>6} {hs['is_gapper'].sum():>8} {rate:>6.1f}% {base*100:>6.1f}% {z:>5.1f}")

# === BUCKET: PM location ===
print("\n" + "="*80)
print("BUCKET: PM location (where close sits in PM range)")
print("="*80)
print(f"{'Bucket':<20} {'Half':>5} {'N':>6} {'Gappers':>8} {'Rate':>7} {'Base':>7} {'z':>6}")
print("-"*80)

buckets_loc = [(0, 20, "bottom 20%"), (20, 40, "20-40%"), (40, 60, "40-60%"),
               (60, 80, "60-80%"), (80, 101, "top 20%")]
for lo, hi, label in buckets_loc:
    mask = (feat["pm_loc"] >= lo) & (feat["pm_loc"] < hi)
    sub = feat[mask]
    if len(sub) < 30:
        print(f"  {label}: {len(sub)} (skip)")
        continue
    for half_label, base in [("half1", base1), ("half2", base2)]:
        hs = sub[sub["half"] == half_label]
        n = len(hs)
        if n < 10:
            continue
        rate = hs["is_gapper"].mean() * 100
        se = np.sqrt(rate * (1 - rate) / n) if rate > 0 and rate < 1 else 0.001
        z = (rate - base) / se if se > 0 else 0
        print(f"  {label:<18} {half_label:>5} {n:>6} {hs['is_gapper'].sum():>8} {rate:>6.1f}% {base*100:>6.1f}% {z:>5.1f}")

# === BY GROUP ===
print("\n" + "="*80)
print("BY GROUP: PM vol > 200% MA20 and PM range > 3%")
print("="*80)
print(f"{'Group':>8} {'N':>6} {'Gappers':>8} {'Rate':>7} {'Base':>7}")
print("-"*80)

for g in ["SOXL", "HighVol", "MegaCap"]:
    sub_g = feat[feat["group"] == g]
    gapper_rate = sub_g["is_gapper"].mean() * 100
    print(f"  {g:>8} {len(sub_g):>6} {sub_g['is_gapper'].sum():>8} {gapper_rate:>6.1f}%")
    # PM vol > 200%
    hv = sub_g[sub_g["vol_ratio"] > 200]
    if len(hv) > 0:
        hv_rate = hv["is_gapper"].mean() * 100
        print(f"    PM vol>200%: {len(hv):>6} {hv['is_gapper'].sum():>6} {hv_rate:>6.1f}%")
    # PM range > 3%
    hr = sub_g[sub_g["pm_range"] > 3]
    if len(hr) > 0:
        hr_rate = hr["is_gapper"].mean() * 100
        print(f"    PM range>3%: {len(hr):>6} {hr['is_gapper'].sum():>6} {hr_rate:>6.1f}%")
    # Both
    bb = sub_g[(sub_g["vol_ratio"] > 200) & (sub_g["pm_range"] > 3)]
    if len(bb) > 0:
        bb_rate = bb["is_gapper"].mean() * 100
        print(f"    Both:        {len(bb):>6} {bb['is_gapper'].sum():>6} {bb_rate:>6.1f}%")

# === PM volume summary stats ===
print("\n" + "="*80)
print("PM VOLUME STATS by group")
print("="*80)
for g in ["SOXL", "HighVol", "MegaCap"]:
    sub_g = feat[feat["group"] == g]
    pmv = sub_g["pm_vol"]
    print(f"  {g}: median PM vol = {pmv.median():.0f}, mean = {pmv.mean():.0f}, "
          f"zero PM days = {(pmv == 0).sum()}")

# === Zero-vol bar counts ===
print("\n" + "="*80)
print("ZERO-VOL BARS IN PM")
print("="*80)
print(f"Median zero-vol bars: {feat['zero_vol_bars'].median()}")
print(f"Days with >10 zero-vol bars: {(feat['zero_vol_bars'] > 10).sum()}")
print(f"Days with 0 zero-vol bars: {(feat['zero_vol_bars'] == 0).sum()}")

feat.to_csv("/workspace/ensembles/premarket_movers/work/step2_clean.csv", index=False)
print(f"\nSaved {len(feat)} ticker-days to step2_clean.csv")