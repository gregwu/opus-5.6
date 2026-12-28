"""Step 2b: Half analysis for PM volume and PM range. Uses binom_test for proportions."""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

df = pd.read_csv("/workspace/ensembles/premarket_movers/work/step2_features.csv")
df["date"] = pd.to_datetime(df["date"])
df["half"] = df["date"].apply(lambda d: "half1" if d < pd.Timestamp("2025-07-01") else "half2")

print(f"Total ticker-days: {len(df)}")
print(f"Gappers: {df['is_gapper'].sum()}")
print(f"Half1 (2024-04..2025-06): {len(df[df.half=='half1'])} ticker-days")
print(f"Half2 (2025-07..2026-10): {len(df[df.half=='half2'])} ticker-days")

def t_stats_for_proportion(successes, n, base_rate=0.03):
    """Return z-statistic for proportion test vs base rate."""
    if n < 5:
        return float('nan')
    p_hat = successes / n
    se = np.sqrt(base_rate * (1 - base_rate) / n)
    if se == 0:
        return float('nan')
    z = (p_hat - base_rate) / se
    return z

# === PM VOLUME vs MA20 ===
print("\n=== PM VOLUME vs MA20 — BOTH HALVES ===")
for bmin, bmax, label in [(0, 50, "<50%"), (50, 100, "50-100%"), (100, 200, "100-200%"), 
                           (200, 500, "200-500%"), (500, 10000, ">500%")]:
    print(f"\n--- {label} ---")
    for half in ["half1", "half2"]:
        mask = (df["pm_vol_vs_ma20_pct"] >= bmin) & (df["pm_vol_vs_ma20_pct"] < bmax) & (df["half"] == half)
        sub = df[mask]
        if len(sub) < 10:
            print(f"  {half}: n={len(sub)} (skip)")
            continue
        gr = sub["is_gapper"].sum() / len(sub) * 100
        t_stat = t_stats_for_proportion(sub["is_gapper"].sum(), len(sub))
        print(f"  {half}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}% (z={t_stat:.2f})")

# === PM RANGE ===
print("\n=== PM RANGE — BOTH HALVES ===")
p50 = df["pm_range"].quantile(0.50)
p80 = df["pm_range"].quantile(0.80)
print(f"  Percentiles: p50={p50:.2f}, p80={p80:.2f}")

for bmin, bmax, label in [(0, p50, "bottom 50%"), (p50, p80, "50-80%"), (p80, 10000, "top 20%")]:
    print(f"\n--- {label} ---")
    for half in ["half1", "half2"]:
        mask = (df["pm_range"] >= bmin) & (df["pm_range"] < bmax) & (df["half"] == half)
        sub = df[mask]
        if len(sub) < 10:
            print(f"  {half}: n={len(sub)} (skip)")
            continue
        gr = sub["is_gapper"].sum() / len(sub) * 100
        t_stat = t_stats_for_proportion(sub["is_gapper"].sum(), len(sub))
        print(f"  {half}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}% (z={t_stat:.2f})")

# === PM LOCATION ===
print("\n=== PM LOCATION — BOTH HALVES ===")
for bmin, bmax, label in [(0, 20, "bottom 20%"), (20, 40, "20-40%"), (40, 60, "40-60%"), 
                           (60, 80, "60-80%"), (80, 101, "top 20%")]:
    print(f"\n--- {label} ---")
    for half in ["half1", "half2"]:
        mask = (df["pm_loc"] >= bmin) & (df["pm_loc"] < bmax) & (df["half"] == half)
        sub = df[mask]
        if len(sub) < 10:
            print(f"  {half}: n={len(sub)} (skip)")
            continue
        gr = sub["is_gapper"].sum() / len(sub) * 100
        t_stat = t_stats_for_proportion(sub["is_gapper"].sum(), len(sub))
        print(f"  {half}: {sub['is_gapper'].sum()}/{len(sub)} = {gr:.1f}% (z={t_stat:.2f})")

# === BY GROUP ===
print("\n=== PM VOLUME vs MA20 — BY GROUP ===")
for group in ["SOXL", "HighVol", "MegaCap"]:
    sub = df[df.group == group]
    base = sub["is_gapper"].sum() / len(sub) * 100 if len(sub) > 0 else 0
    print(f"\n--- {group} (base={base:.1f}%) ---")
    for bmin, bmax, label in [(0, 100, "<MA20"), (100, 200, "100-200%"), (200, 5000, ">200%")]:
        mask = sub["pm_vol_vs_ma20_pct"].between(bmin, bmax)
        s2 = sub[mask]
        if len(s2) < 10:
            print(f"  {label}: n={len(s2)} (skip)")
            continue
        gr2 = s2["is_gapper"].sum() / len(s2) * 100
        print(f"  {label}: {gr2:.1f}% ({len(s2)} ticker-days)")