"""07_measure_vwap.py (CLEAN rewrite v2, turn 38) - Step 7: VWAP features as of 06:30 PT.

Vectorized: per-date aggregates computed once with groupby, no repeated DataFrame scans.
Canonical label (same as work/04_measure_htf.py): NY date, open = 09:30 ET, first hour
09:30-10:30 ET, is_gapper = (fh_high - open)/open >= 5%.

Features (known at or before 06:30 PT = 09:30 ET):
1. pm_vwap_dist: last PM price (04:00-09:30 ET) / PM VWAP - 1, %; pm_volume = shares behind it.
2. pm_vwap_reclaim: price below PM VWAP earlier in PM, last PM close above it (early = PM bars
   before the last 60).
3. prior_vwap_dist: last PM price / prior-session RTH VWAP (09:30-16:00 ET prior NY date) - 1, %.
4. vwap_dist_from_low: last PM price / VWAP anchored at the lowest RTH low of the last 20 NY
   dates (RTH bars of those dates + today's PM bars) - 1, %.
"""
import sys
sys.path.insert(0, "/workspace")
import os
import warnings
import numpy as np
import pandas as pd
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
for ticker in TICKERS:
    path = f"{DATA_DIR}/{ticker}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"],
                     usecols=["timestamp","open","high","low","close","volume"])
    df = df.sort_values("timestamp").reset_index(drop=True)  # explicit reset; sort_index does nothing (RangeIndex)
    ny = pd.DatetimeIndex(df["timestamp"]).tz_localize("UTC").tz_convert("America/New_York")
    et_m = (ny.hour * 60 + ny.minute).values
    keep = (et_m >= 240) & (et_m < 960)
    df = df[keep]
    ny = ny[keep]; et_m = et_m[keep]
    df["_date"] = ny.date
    df["_et"] = et_m
    df["_tpv"] = (df["high"] + df["low"] + df["close"]) / 3.0 * df["volume"]

    g = df.groupby("_date")
    def safe_first(x):
        m = x["_et"] == 570
        return x.loc[m, "open"].iloc[0] if m.any() else np.nan
    def safe_max(x):
        m = (x["_et"] >= 570) & (x["_et"] < 630)
        return x.loc[m, "high"].max() if m.any() else np.nan
    def rth_sum(x, col):
        m = (x["_et"] >= 570) & (x["_et"] < 960)
        return x.loc[m, col].sum()
    def rth_min(x):
        m = (x["_et"] >= 570) & (x["_et"] < 960)
        return x.loc[m, "low"].min() if m.any() else np.nan
    def pm_sum(x, col):
        m = x["_et"] < 570
        return x.loc[m, col].sum() if m.any() else 0.0
    agg = g.apply(lambda x: pd.Series({
        "open": safe_first(x), "fh_high": safe_max(x),
        "rth_pv": rth_sum(x, "_tpv"), "rth_v": rth_sum(x, "volume"),
        "rth_minlow": rth_min(x),
        "pm_pv": pm_sum(x, "_tpv"), "pm_v": pm_sum(x, "volume"),
    }))
    agg = agg.reset_index()
    # last PM close and reclaim flag per date (computed on boolean-masked frames to avoid
    # apply-on-subset quirks; groupby index is the NY date, same for agg and pmf)
    et = df["_et"]
    pm_mask = et < 570
    pm_df = df[pm_mask]
    pmg = pm_df.groupby("_date")
    last_pm_close = pmg["close"].last()
    reclaim_vals = {}
    for dname, x in pmg:
        if len(x) < 60:
            reclaim_vals[dname] = 0
            continue
        early = x.iloc[:-60]
        ev = early["_tpv"].sum(); ecv = early["volume"].sum()
        if ecv <= 0:
            reclaim_vals[dname] = 0
            continue
        early_vwap = ev / ecv
        reclaim_vals[dname] = int(((early["close"] < early_vwap).any()) and x["close"].iloc[-1] > early_vwap)
    reclaim = pd.Series(reclaim_vals)
    pmf = pd.DataFrame({"last_pm_close": last_pm_close, "reclaim": reclaim}).reset_index()
    pmf.columns = ["_date", "last_pm_close", "reclaim"]
    agg = agg.merge(pmf, on="_date", how="left")
    agg = agg[(agg["open"].notna()) & (agg["fh_high"].notna()) & (agg["open"] > 0)]
    agg["is_gapper"] = ((agg["fh_high"] - agg["open"]) / agg["open"] >= 0.05).astype(int)

    # prior-session RTH VWAP (shift by one date row)
    agg["prior_rth_pv"] = agg["rth_pv"].shift(1)
    agg["prior_rth_v"] = agg["rth_v"].shift(1)
    # 20-session low-anchored VWAP: lowest RTH low of the last 20 dates, then cumulative
    # RTH pv/v from that date through yesterday + today's PM pv/v. Explicit loop (no
    # rolling.apply idxmin, which is fragile when the frame index is dates).
    minlows = agg["rth_minlow"].values  # NaN where no RTH bars that date
    n = len(agg)
    aprime = np.full(n, -1)
    for i in range(n):
        lo = max(0, i - 19)
        w = minlows[lo:i + 1]
        ww = w[~np.isnan(w)]
        if len(ww) > 0:
            aprime[i] = lo + int(np.argmin(np.where(np.isnan(w), np.inf, w)))
    cum_rth_pv = agg["rth_pv"].fillna(0).cumsum()
    cum_rth_v = agg["rth_v"].fillna(0).cumsum()
    la_pv = np.full(n, np.nan); la_v = np.full(n, np.nan)
    for i in range(n):
        if i < 20:
            continue
        ap = aprime[i]
        if ap < 0:
            continue
        # RTH pv/v from anchor date through yesterday = cum(i-1) - cum(ap-1)
        la_pv[i] = (cum_rth_pv.iloc[i-1] - (cum_rth_pv.iloc[ap-1] if ap > 0 else 0.0))
        la_v[i] = (cum_rth_v.iloc[i-1] - (cum_rth_v.iloc[ap-1] if ap > 0 else 0.0))
        # add today's PM
        la_pv[i] += agg["pm_pv"].iloc[i] if not pd.isna(agg["pm_pv"].iloc[i]) else 0.0
        la_v[i] += agg["pm_v"].iloc[i] if not pd.isna(agg["pm_v"].iloc[i]) else 0.0
    agg["la_vwap"] = np.where(la_v > 0, la_pv / la_v, np.nan)

    for _, row in agg.iterrows():
        ny_dt = pd.Timestamp(row["_date"])  # iterrows yields RangeIndex after merge, not the date
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue
        if pd.isna(row["is_gapper"]):  # no bar complete before the 06:30 PT cutoff -> no label
            continue
        half = "half1" if ny_dt < pd.Timestamp("2025-07-01") else "half2"
        lpc = row["last_pm_close"]
        pm_vwap_dist = (lpc / (row["pm_pv"] / row["pm_v"]) - 1) * 100 if (row["pm_v"] > 0 and not pd.isna(lpc)) else np.nan
        prior_vwap_dist = np.nan
        if not pd.isna(row["prior_rth_v"]) and row["prior_rth_v"] > 0 and not pd.isna(lpc):
            prior_vwap_dist = (lpc / (row["prior_rth_pv"] / row["prior_rth_v"]) - 1) * 100
        vwap_dist_from_low = np.nan
        if not pd.isna(row["la_vwap"]) and row["la_vwap"] > 0 and not pd.isna(lpc):
            vwap_dist_from_low = (lpc / row["la_vwap"] - 1) * 100
        results.append({
            "ticker": ticker, "group": grp(ticker), "half": half,
            "is_gapper": int(row["is_gapper"]),
            "pm_vwap_dist": pm_vwap_dist,
            "pm_vwap_reclaim": int(row["reclaim"]) if not pd.isna(row["reclaim"]) else 0,
            "pm_volume": float(row["pm_v"]) if not pd.isna(row["pm_v"]) else 0.0,
            "prior_vwap_dist": prior_vwap_dist, "vwap_dist_from_low": vwap_dist_from_low,
        })
    print(f"{ticker}: {len(agg)} dates", flush=True)

out = pd.DataFrame(results)
print(f"rows={len(out)}  gappers={int(out.is_gapper.sum())} ({out.is_gapper.mean()*100:.2f}%)")
for hl in ["half1","half2"]:
    s = out[out.half == hl]
    print(f"  {hl}: n={len(s)} gappers={int(s.is_gapper.sum())} base={s.is_gapper.mean()*100:.2f}%")
print("by group:", {gname: f"n={len(s)} g={int(s.is_gapper.sum())} {s.is_gapper.mean()*100:.1f}%"
                    for gname, s in out.groupby("group")})

h1 = out[out.half == "half1"]; h2 = out[out.half == "half2"]
b1r, b2r = h1.is_gapper.mean()*100, h2.is_gapper.mean()*100

def rate_line(label, mask):
    def f(s, base):
        n = len(s)
        if n == 0: return "n=0"
        return f"n={n} {s.is_gapper.mean()*100:.1f}% (base {base:.1f}%)"
    s1, s2 = h1[mask[h1.index]], h2[mask[h2.index]]
    print(f"  {label:<36} H1 {f(s1,b1r):<30} H2 {f(s2,b2r):<30}")

print("\n=== PM VWAP DISTANCE buckets (last PM price vs PM VWAP, %) ===")
for lo, hi, lab in [(-100,-3,"<-3%"),(-3,-1,"-3 to -1%"),(-1,0,"-1 to 0%"),
                    (0,1,"0-1%"),(1,3,"1-3%"),(3,100,">3%")]:
    rate_line(f"pm_vwap_dist {lab}", (out.pm_vwap_dist >= lo) & (out.pm_vwap_dist < hi))

print("\n=== PM VWAP RECLAIM ===")
rate_line("pm_vwap_reclaim=1", out.pm_vwap_reclaim == 1)
rate_line("pm_vwap_reclaim=0", out.pm_vwap_reclaim == 0)

print("\n=== PRIOR-SESSION VWAP DISTANCE (last PM price vs prior RTH VWAP, %) ===")
for lo, hi, lab in [(-100,-3,"<-3%"),(-3,-1,"-3 to -1%"),(-1,0,"-1 to 0%"),
                    (0,1,"0-1%"),(1,3,"1-3%"),(3,100,">3%")]:
    rate_line(f"prior_vwap_dist {lab}", (out.prior_vwap_dist >= lo) & (out.prior_vwap_dist < hi))

print("\n=== 20-SESSION LOW-ANCHORED VWAP DISTANCE (%) ===")
for lo, hi, lab in [(-100,-10,"<-10%"),(-10,-5,"-10 to -5%"),(-5,-2,"-5 to -2%"),
                    (-2,0,"-2 to 0%"),(0,2,"0-2%"),(2,5,"2-5%"),(5,100,">5%")]:
    rate_line(f"vwap_dist_from_low {lab}", (out.vwap_dist_from_low >= lo) & (out.vwap_dist_from_low < hi))

print("\n=== PM VOLUME (shares) ===")
for lo, hi, lab in [(0,1,"<1k"),(1000,10000,"1k-10k"),(10000,100000,"10k-100k"),
                    (100000,1e9,">100k")]:
    rate_line(f"pm_volume {lab}", (out.pm_volume >= lo) & (out.pm_volume < hi))

print("\n=== BY GROUP: pm_vwap_dist >=1% ===")
for gname in ["All","HighVol","SOXL","MegaCap"]:
    sub = out if gname == "All" else out[out.group == gname]
    h1g = sub[sub.half == "half1"]; h2g = sub[sub.half == "half2"]
    b1g, b2g = h1g.is_gapper.mean()*100, h2g.is_gapper.mean()*100
    m = sub.pm_vwap_dist >= 1
    def f(s, base):
        n = len(s)
        if n == 0: return "n=0"
        return f"n={n} {s.is_gapper.mean()*100:.1f}% (base {base:.1f}%)"
    print(f"  {gname:<10} H1 {f(h1g[m[h1g.index]],b1g):<32} H2 {f(h2g[m[h2g.index]],b2g):<32}")

print("\nDone.")
