"""Verify gapper counts against human's 426/14428."""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import os
from backtests.minute_tools import bars, daily, pt_minutes, pt_date, et_minutes

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = sorted(f for f in os.listdir(DATA_DIR) if f.endswith("_1m.csv"))

total_days_all = 0
total_gappers_all = 0

for ticker in TICKERS:
    df = pd.read_csv(f"{DATA_DIR}/{ticker}", parse_dates=["timestamp"])
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    
    ny_tz = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = np.asarray(ny_tz.hour * 60 + ny_tz.minute)
    
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = df[valid_mask].copy()
    ny_dates_arr = ny_tz[valid_mask].date
    
    # Total NY dates (no filters)
    all_dates = sorted(set(ny_dates_arr))
    total_days_all += len(all_dates)
    
    # Gappers: 09:30 open, first-hour high
    gappers = 0
    for ny_date in all_dates:
        mask = np.asarray(ny_dates_arr) == ny_date
        day_df = d_valid.iloc[np.where(mask)[0]].copy()
        
        rth_mask = day_df.index.map(lambda x: (pd.DatetimeIndex(x, tz="UTC").tz_convert("America/New_York").hour * 60 + pd.DatetimeIndex(x, tz="UTC").tz_convert("America/New_York").minute)) == 570
        if rth_mask.any():
            open_price = day_df.loc[rth_mask, "open"].iloc[0]
        else:
            open_price = day_df["open"].iloc[0]
        if open_price <= 0:
            continue
        fh_mask = day_df.index.map(lambda x: (pd.DatetimeIndex(x, tz="UTC").tz_convert("America/New_York").hour * 60 + pd.DatetimeIndex(x, tz="UTC").tz_convert("America/New_York").minute))
        fh = day_df[(fh_mask >= 570) & (fh_mask < 630)]
        if len(fh) == 0:
            continue
        fh_high = fh["high"].max()
        if (fh_high - open_price) / open_price * 100 >= 5.0:
            gappers += 1
    
    print(f"{ticker}: {len(all_dates)} days, {gappers} gappers")
    total_gappers_all += gappers

print(f"\nTotal: {total_days_all} days, {total_gappers_all} gappers")
print(f"Human: 14428 days, 426 gappers")