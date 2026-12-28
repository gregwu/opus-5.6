"""06_measure_step6.py - Step 6: volume spike on 1h/4h, yesterday's RVOL.
Also: combine with de_1h<-4 to see if volume amplifies the signal."""
import sys, time
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")
from backtests.minute_tools import bars, daily

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

start = time.time()
results = []

for ticker in TICKERS:
    t0 = time.time()
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    
    tz_ny = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    d["_ny_date"] = np.asarray(tz_ny.date)
    d["_close_pt"] = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/Los_Angeles").hour * 60 + \
                     pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/Los_Angeles").minute
    
    d_1h = bars(d, 60)
    d_4h = bars(d, 240)
    d_daily = daily(d)
    
    d_1h["_close_pt"] = pd.DatetimeIndex(d_1h.index).tz_localize("UTC").tz_convert("America/Los_Angeles").hour * 60 + \
                        pd.DatetimeIndex(d_1h.index).tz_localize("UTC").tz_convert("America/Los_Angeles").minute
    d_4h["_close_pt"] = pd.DatetimeIndex(d_4h.index).tz_localize("UTC").tz_convert("America/Los_Angeles").hour * 60 + \
                        pd.DatetimeIndex(d_4h.index).tz_localize("America/Los_Angeles").minute
    d_1h["_ny_date"] = pd.DatetimeIndex(d_1h.index).tz_localize("UTC").tz_convert("America/New_York").date
    d_4h["_ny_date"] = pd.DatetimeIndex(d_4h.index).tz_localize("UTC").tz_convert("America/New_York").date
    d_daily["_ny_date"] = d_daily.index.date
    
    # Rolling volume averages on 1h and 4h
    d_1h["mv20vol"] = d_1h["volume"].rolling(20, min_periods=20).mean()
    d_4h["mv20vol"] = d_4h["volume"].rolling(20, min_periods=20).mean()
    
    # Daily RVOL: daily volume / 20-session moving average
    d_daily["rvol20"] = d_daily["volume"].rolling(20, min_periods=20).mean()
    d_daily["rvol"] = np.where(d_daily["rvol20"] > 0, d_daily["volume"] / d_daily["rvol20"], np.nan)
    
    # Filter pre-06:30
    d_1h_p = d_1h[d_1h["_close_pt"] <= 389]
    d_4h_p = d_4h[d_4h["_close_pt"] <= 389]
    
    all_dates = sorted(set(d["_ny_date"]))
    
    for nd in all_dates:
        if pd.Timestamp(nd) >= pd.Timestamp("2026-11-01"):
            continue
        
        # Last 1h bar per date before 06:30
        try:
            last_1h = d_1h_p[d_1h_p["_ny_date"] == nd].iloc[-1]
            last_4h = d_4h_p[d_4h_p["_ny_date"] == nd].iloc[-1]
        except (IndexError, KeyError):
            continue
        
        vs1 = np.nan
        if not pd.isna(last_1h.get("mv20vol", np.nan)) and last_1h["mv20vol"] > 0:
            vs1 = last_1h["volume"] / last_1h["mv20vol"]
        
        vs4 = np.nan
        if not pd.isna(last_4h.get("mv20vol", np.nan)) and last_4h["mv20vol"] > 0:
            vs4 = last_4h["volume"] / last_4h["mv20vol"]
        
        # Yesterday's RVOL: find the previous RTH date
        ny_date = pd.Timestamp(nd).date()
        prev_date_str = str(ny_date - pd.Timedelta(days=1))
        if prev_date_str in d_daily.index.strftime("%Y-%m-%d").values:
            prev_row = d_daily[d_daily.index.strftime("%Y-%m-%d") == prev_date_str]
            rvol = prev_row["rvol"].iloc[0] if len(prev_row) > 0 and not pd.isna(prev_row["rvol"].iloc[0]) else np.nan
        else:
            rvol = np.nan
        
        results.append({
            "ticker": ticker, "date": pd.Timestamp(nd), "group": grp(ticker),
            "vs_1h": vs1, "vs_4h": vs4, "rvol": rvol
        })
    
    print(f"  {ticker} {time.time()-t0:.1f}s", flush=True)

out = pd.DataFrame(results)
out["half"] = out["date"].apply(lambda d: "half1" if pd.Timestamp(d) < pd.Timestamp("2025-07-01") else "half2")

# Load labels from 04_bucket_htf approach
print("\nComputing labels...", flush=True)
label_rows = []
for ticker in TICKERS:
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    tz_ny = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    d["_ny_date"] = np.asarray(tz_ny.date)
    m = np.asarray(tz_ny.hour * 60 + tz_ny.minute)
    rth = (m >= 570) & (m < 960)
    if rth.sum() < 2: continue
    rth_d = d[rth].copy()
    all_dates = sorted(set(rth_d["_ny_date"]))
    for i, nd in enumerate(all_dates):
        day_rth = rth_d[rth_d["_ny_date"] == nd]
        if day_rth.empty: continue
        open_price = day_rth["open"].iloc[0]
        if i == 0: continue
        prev_date = all_dates[i-1]
        prev_rth = rth_d[rth_d["_ny_date"] == prev_date]
        if prev_rth.empty: continue
        prev_close = prev_rth["close"].iloc[-1]
        day_60min = day_rth.head(60)
        if day_60min.empty: continue
        high_60 = day_60min["high"].max()
        gapper = 1 if high_60 >= open_price * 1.05 else 0
        label_rows.append({"ticker": ticker, "date": pd.Timestamp(nd), "gapper": gapper})

labels = pd.DataFrame(label_rows)
labels_r = labels.drop(columns=["half"], errors="ignore")
merged = out.merge(labels_r, on=["ticker", "date"], how="inner")

print(f"\nMerged: {len(merged)} rows")
for h in ["half1", "half2"]:
    sub = merged[merged["half"]==h]
    base = (sub["gapper"]==1).mean()
    print(f"  Half {h}: base={base:.3%}, n={len(sub)}")

# Volume spike buckets on 1h
print("\n\n=== VOLUME SPIKE 1h ===")
for half in ["half1", "half2"]:
    sub = merged[(merged["half"]==half) & (merged["vs_1h"].notna())]
    base = (sub["gapper"]==1).mean()
    for cut in [0, 1, 2, 4, 8]:
        lo = cut
        if lo == 0:
            mask = sub["vs_1h"] <= cut
            lbl = f"<={cut:.0f}x"
        else:
            mask = sub["vs_1h"] > cut
            lbl = f">{cut:.0f}x"
        n = mask.sum()
        if n < 5: continue
        rate = (sub.loc[mask, "gapper"]==1).mean()
        print(f"  {half} | {lbl:>8} | n={n:>5} | rate={rate:.3%} (base={base:.3%})")

# Volume spike buckets on 4h
print("\n\n=== VOLUME SPIKE 4h ===")
for half in ["half1", "half2"]:
    sub = merged[(merged["half"]==half) & (merged["vs_4h"].notna())]
    base = (sub["gapper"]==1).mean()
    for cut in [0, 1, 2, 4, 8]:
        lo = cut
        if lo == 0:
            mask = sub["vs_4h"] <= cut
            lbl = f"<={cut:.0f}x"
        else:
            mask = sub["vs_4h"] > cut
            lbl = f">{cut:.0f}x"
        n = mask.sum()
        if n < 5: continue
        rate = (sub.loc[mask, "gapper"]==1).mean()
        print(f"  {half} | {lbl:>8} | n={n:>5} | rate={rate:.3%} (base={base:.3%})")

# RVOL buckets (yesterday's volume / 20-session avg)
print("\n\n=== YESTERDAY'S RVOL ===")
for half in ["half1", "half2"]:
    sub = merged[(merged["half"]==half) & (merged["rvol"].notna())]
    base = (sub["gapper"]==1).mean()
    for cut in [0, 1, 1.5, 2, 3, 5]:
        lo = cut
        if lo == 0:
            mask = sub["rvol"] <= cut
            lbl = f"<={cut:.1f}x"
        else:
            mask = sub["rvol"] > cut
            lbl = f">{cut:.1f}x"
        n = mask.sum()
        if n < 5: continue
        rate = (sub.loc[mask, "gapper"]==1).mean()
        print(f"  {half} | {lbl:>8} | n={n:>5} | rate={rate:.3%} (base={base:.3%})")

# Combined: de_1h<-4 AND vol_1h>2x
print("\n\n=== COMBINATION: de_1h<-4 AND vol_1h>2x ===")
# Load HTF features for de_1h
htf = pd.read_csv("/workspace/ensembles/premarket_movers/work/htf_features.csv")
htf["date"] = pd.to_datetime(htf["date"])
htf["half"] = htf["date"].apply(lambda d: "half1" if pd.Timestamp(d) < pd.Timestamp("2025-07-01") else "half2")
htf["de_1h_flag"] = htf["de_1h"] < -4

combined = merged.merge(htf[["ticker", "date", "de_1h_flag", "half"]], on=["ticker", "date", "half"], how="inner", suffixes=("", "_htf"))
# de_1h_flag from HTF
print("  de_1h<-4 alone:")
for half in ["half1", "half2"]:
    sub = combined[combined["half"]==half]
    de = sub[sub["de_1h_flag"]==True]
    base = (sub["gapper"]==1).mean()
    if len(de) > 0:
        print(f"    {half}: n={len(de)}, rate={de['gapper'].mean():.3%}")

print("  de_1h<-4 AND vs_1h>2x:")
for half in ["half1", "half2"]:
    sub = combined[(combined["half"]==half) & (combined["de_1h_flag"]==True)]
    both = sub[sub["vs_1h"].notna() & (sub["vs_1h"] > 2)]
    base = (sub["gapper"]==1).mean()
    if len(both) > 0:
        print(f"    {half}: n={len(both)}, rate={both['gapper'].mean():.3%} (base={base:.3%})")

# Combined: de_1h<-4 AND rvol>2
print("\n  de_1h<-4 AND rvol>2x:")
for half in ["half1", "half2"]:
    sub = combined[(combined["half"]==half) & (combined["de_1h_flag"]==True)]
    both = sub[sub["rvol"].notna() & (sub["rvol"] > 2)]
    base = (sub["gapper"]==1).mean()
    if len(both) > 0:
        print(f"    {half}: n={len(both)}, rate={both['gapper'].mean():.3%}")

# All features combined: de_1h<-4 AND vs_1h>1x (any volume spike)
print("\n  de_1h<-4 AND vs_1h>1x:")
for half in ["half1", "half2"]:
    sub = combined[(combined["half"]==half) & (combined["de_1h_flag"]==True)]
    both = sub[sub["vs_1h"].notna() & (sub["vs_1h"] > 1)]
    base = (sub["gapper"]==1).mean()
    if len(both) > 0:
        print(f"    {half}: n={len(both)}, rate={both['gapper'].mean():.3%}")