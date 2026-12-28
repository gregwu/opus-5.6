"""Find where the count differs from human's 426/14428."""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import os

DATA_DIR = "/workspace/data/minute_sip"
TICKERS_SORTED = sorted(f for f in os.listdir(DATA_DIR) if f.endswith("_1m.csv"))

# Count days with and without 30-bar filter, and with/without 09:30 bar requirement
counts_30 = {}
counts_no30 = {}
gappers_30 = {}
gappers_no30 = {}

for ticker in TICKERS_SORTED:
    df = pd.read_csv(f"{DATA_DIR}/{ticker}", parse_dates=["timestamp"])
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    
    ny_tz = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = np.asarray(ny_tz.hour * 60 + ny_tz.minute)
    
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = df[valid_mask].copy()
    ny_dates_arr = np.asarray(ny_tz[valid_mask].date)
    
    all_dates = sorted(set(ny_dates_arr))
    counts_no30[ticker] = len(all_dates)
    
    gappers = 0
    days_30 = 0
    for ny_date in all_dates:
        mask = np.asarray(ny_dates_arr) == ny_date
        day_df = d_valid.iloc[np.where(mask)[0]].copy()
        
        # Check 09:30 bar
        rth_times = day_df.index.map(lambda x: (pd.DatetimeIndex(x, tz="UTC").tz_convert("America/New_York").hour * 60 + pd.DatetimeIndex(x, tz="UTC").tz_convert("America/New_York").minute))
        
        has_0930 = (rth_times == 570).any()
        bar_count = len(day_df)
        
        if bar_count >= 30 and has_0930:
            days_30 += 1
            open_price = day_df.loc[rth_times == 570, "open"].iloc[0]
            fh_mask = (rth_times >= 570) & (rth_times < 630)
            if fh_mask.any():
                fh_high = day_df.loc[fh_mask, "high"].max()
                if (fh_high - open_price) / open_price * 100 >= 5.0:
                    gappers += 1
    
    counts_30[ticker] = days_30
    gappers_30[ticker] = gappers
    gappers_no30[ticker] = gappers  # same for now

print("Ticker           Total  30bar  Gappers_30")
print("-" * 50)
total_30 = 0
total_g30 = 0
total_no30 = 0
total_gno30 = 0

for t in TICKERS_SORTED:
    print(f"{t:16s} {counts_no30[t]:6d} {counts_30[t]:5d} {gappers_30[t]:11d}")
    total_30 += counts_30[t]
    total_g30 += gappers_30[t]
    total_no30 += counts_no30[t]
    total_gno30 += gappers_no30[t]

print(f"\nWith 30-bar filter: {total_30} ticker-days, {total_g30} gappers")
print(f"Without 30-bar:     {total_no30} ticker-days, {total_gno30} gappers")
print(f"Human:              14428 ticker-days, 426 gappers")
print(f"Difference:         {total_no30 - total_gno30 + total_gno30 - total_30} days, {total_gno30 - total_g30} gappers (30bar filter effect)")