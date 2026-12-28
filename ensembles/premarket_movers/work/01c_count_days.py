"""01c_count_days.py - Fix: 09:30 ET open, not first bar open. Count ALL ticker-days."""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]
SOXL_GROUP = ["SOXL"]
HIGH_VOL = ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]

def grp(t):
    if t in SOXL_GROUP: return "SOXL"
    if t in HIGH_VOL: return "HighVol"
    return "MegaCap"

all_results = []
total_days = 0
gapper_days = 0

for ticker in TICKERS:
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    ny_tz = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = np.asarray(ny_tz.hour * 60 + ny_tz.minute)
    valid_mask = (et_mins >= 240) & (et_mins < 960)  # 04:00-16:00 ET
    
    d_valid = d[valid_mask].copy()
    d_valid["_ny_date"] = np.asarray(ny_tz[valid_mask].date)
    d_valid["_et"] = et_mins[valid_mask]
    
    groups = d_valid.groupby("_ny_date")
    ticker_gappers = 0
    ticker_days = 0
    
    for ny_date, grp_df in groups:
        if len(grp_df) < 30:
            continue
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt < pd.Timestamp("2024-04-01") or ny_dt >= pd.Timestamp("2026-11-01"):
            continue
        ticker_days += 1
        total_days += 1
        
        # FIND THE 09:30 ET OPEN: the bar whose ET range starts at 570
        rth_mask = grp_df["_et"] == 570  # 09:30 ET bar
        if rth_mask.sum() > 0:
            open_price = grp_df.loc[grp_df["_et"] == 570, "open"].iloc[0]
        else:
            open_price = grp_df["open"].iloc[0]  # fallback
        
        if open_price <= 0:
            continue
        
        # First hour: 09:30-10:30 ET (minutes 570-629, i.e. the first 60 bars after 09:30)
        fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] < 630)]
        if len(fh) < 5:
            continue
        
        fh_high = fh["high"].max()
        pct_move = (fh_high - open_price) / open_price * 100
        
        is_gapper = pct_move >= 5.0
        if is_gapper:
            ticker_gappers += 1
            gapper_days += 1
            all_results.append({"ticker": ticker, "group": grp(ticker), "date": ny_date, "pct_move": pct_move})
    
    print(f"{ticker}: {ticker_days} days in range, {ticker_gappers} gappers")

print(f"\n=== FIXED: {gapper_days} gappers out of {total_days} ticker-days (2024-04 to 2026-10) ===")
print(f"Rate: {gapper_days/total_days*100:.1f}%")
print(f"Human: 426 / 14,428 = {426/14428*100:.1f}%")

# Also count with all data (2022+) for comparison
print("\n=== ALL DATA (2022+) ===")
total_all = 0
gapper_all = 0
for ticker in TICKERS:
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    ny_tz = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = np.asarray(ny_tz.hour * 60 + ny_tz.minute)
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = d[valid_mask].copy()
    d_valid["_ny_date"] = np.asarray(ny_tz[valid_mask].date)
    d_valid["_et"] = et_mins[valid_mask]
    groups = d_valid.groupby("_ny_date")
    tg = 0; td = 0
    for ny_date, grp_df in groups:
        if len(grp_df) < 30: continue
        td += 1
        rth_mask = grp_df["_et"] == 570
        if rth_mask.sum() > 0:
            open_price = grp_df.loc[rth_mask, "open"].iloc[0]
        else:
            open_price = grp_df["open"].iloc[0]
        if open_price <= 0: continue
        fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] < 630)]
        if len(fh) < 5: continue
        if (fh["high"].max() - open_price) / open_price * 100 >= 5.0: tg += 1
    total_all += td
    gapper_all += tg
    print(f"  {ticker}: {tg}/{td} = {tg/td*100:.1f}%")
print(f"  ALL: {gapper_all}/{total_all} = {gapper_all/total_all*100:.1f}%")