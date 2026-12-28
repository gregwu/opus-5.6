"""Diagnose count discrepancy: 419/14131 vs human 426/14428."""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import os

DATA_DIR = "/workspace/data/minute_sip"
TICKERS_SORTED = sorted(f for f in os.listdir(DATA_DIR) if f.endswith("_1m.csv"))

# Count days with various filters
for ticker in TICKERS_SORTED:
    df = pd.read_csv(f"{DATA_DIR}/{ticker}", parse_dates=["timestamp"])
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    
    ny_tz = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = np.asarray(ny_tz.hour * 60 + ny_tz.minute)
    
    # All valid bars (04:00-16:00 ET)
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = df[valid_mask].copy()
    ny_dates_arr = np.asarray(ny_tz[valid_mask].date)
    et_mins_valid = et_mins[valid_mask]
    
    # Total NY dates (no filters)
    all_dates = sorted(set(ny_dates_arr))
    
    # Days with >= 30 bars
    days_30 = 0
    # Days with 09:30 ET bar
    days_0930 = 0
    # Days with both
    days_both = 0
    # Gappers
    gappers = 0
    # Total gappers across all dates
    total_gaps = 0
    
    for ny_date in all_dates:
        date_mask = ny_dates_arr == ny_date
        day_df = d_valid[date_mask]
        day_et = et_mins_valid[date_mask]
        
        bar_count = len(day_df)
        has_0930 = 570 in day_et
        
        if bar_count >= 30:
            days_30 += 1
        if has_0930:
            days_0930 += 1
        if bar_count >= 30 and has_0930:
            days_both += 1
            
        if bar_count < 30 or not has_0930:
            continue
            
        open_price = day_df.loc[day_et == 570, "open"].iloc[0]
        if open_price <= 0:
            continue
        
        fh_mask = (day_et >= 570) & (day_et < 630)
        if fh_mask.sum() == 0:
            continue
        
        fh_high = day_df.loc[fh_mask, "high"].max()
        if (fh_high - open_price) / open_price * 100 >= 5.0:
            gappers += 1
            total_gaps += 1
    
    print(f"{ticker:8s}: total_dates={len(all_dates):4d}  >=30b={days_30:4d}  has0930={days_0930:4d}  both={days_both:4d}  gappers={gappers}")

print("\n--- Totals ---")
print(f"Human: 14428 days, 426 gappers")