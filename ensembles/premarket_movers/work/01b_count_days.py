"""01b_count_days.py - Count ALL ticker-days, not just gappers, and compare definition."""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
from backtests.minute_tools import daily

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]
SOXL_GROUP = ["SOXL"]
HIGH_VOL = ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]

def grp(t):
    if t in SOXL_GROUP: return "SOXL"
    if t in HIGH_VOL: return "HighVol"
    return "MegaCap"

results = []
total_days = 0
gapper_days = 0

for ticker in TICKERS:
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    
    try:
        d_daily = daily(d)
    except:
        continue
    
    ny_tz = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    ny_dates = ny_tz.date
    et_mins = np.asarray(ny_tz.hour * 60 + ny_tz.minute)
    
    # Filter to valid bars (04:00 ET to 16:00 ET)
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = d[valid_mask].copy()
    d_valid["_ny_date"] = np.asarray(ny_tz[valid_mask].date)
    d_valid["_et"] = et_mins[valid_mask]
    
    groups = d_valid.groupby("_ny_date")
    
    ticker_gappers = 0
    ticker_days = 0
    
    for ny_date, grp_df in groups:
        if len(grp_df) < 30:
            continue
        
        # Check date range
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt < pd.Timestamp("2024-04-01") or ny_dt >= pd.Timestamp("2026-11-01"):
            continue
            
        ticker_days += 1
        total_days += 1
        
        open_price = grp_df["open"].iloc[0]
        if open_price <= 0:
            continue
        
        # First hour: 09:30-10:30 ET (570-630 mins)
        fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] <= 630)]
        if len(fh) < 5:
            continue
        
        fh_high = fh["high"].max()
        pct_move = (fh_high - open_price) / open_price * 100
        
        is_gapper = pct_move >= 5.0
        if is_gapper:
            ticker_gappers += 1
            gapper_days += 1
            g = grp(ticker)
            results.append({"ticker": ticker, "group": g, "date": ny_date, "pct_move": pct_move})
    
    print(f"{ticker}: {ticker_days} days in range {ticker_gappers} gappers, earliest={d_valid['_ny_date'].min()}, latest={d_valid['_ny_date'].max()}")

print(f"\n=== TOTAL: {gapper_days} gappers out of {total_days} ticker-days (2024-04 to 2026-10) ===")
print(f"Rate: {gapper_days/total_days*100:.1f}%")
print(f"\nHuman base rate: 426 / 14,428 = {426/14428*100:.1f}%")

# Per group
if results:
    rgdf = pd.DataFrame(results)
    print("\n=== Gappers by group (all data 2022+) ===")
    # Recount without date filter for full comparison
    total_all = 0
    gapper_all = 0
    for ticker in TICKERS:
        d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
        try:
            d_daily = daily(d)
        except:
            continue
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
            open_price = grp_df["open"].iloc[0]
            if open_price <= 0: continue
            fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] <= 630)]
            if len(fh) < 5: continue
            if (fh["high"].max() - open_price) / open_price * 100 >= 5.0: tg += 1
        total_all += td
        gapper_all += tg
        print(f"  {ticker}: {tg}/{td} = {tg/td*100:.1f}%")
    print(f"\n  ALL DATA: {gapper_all}/{total_all} = {gapper_all/total_all*100:.1f}%")

# Save gappers
if results:
    pd.DataFrame(results).to_csv("/workspace/ensembles/premarket_movers/work/gapper_details.csv", index=False)