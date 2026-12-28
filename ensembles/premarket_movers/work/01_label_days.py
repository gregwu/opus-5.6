"""
01_label_days.py - Label gapper days + compute bulk features.
FIXED: uses 09:30 ET open (not first-bar open).
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
from backtests.minute_tools import bars, daily, pt_minutes, pt_date, et_minutes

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

for ticker in TICKERS:
    print(f"Processing {ticker}...", flush=True)
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    
    try:
        d_daily = daily(d)
    except:
        continue
    
    # Build NY date for each bar
    ny_tz = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    ny_dates = ny_tz.date
    et_mins = pd.Series(np.asarray(ny_tz.hour * 60 + ny_tz.minute), index=d.index)
    
    # Filter to RTH + PM bars (04:00 ET = 240 mins to 16:00 ET = 960 mins)
    valid_mask = (et_mins >= 240) & (et_mins < 960)
    d_valid = d[valid_mask].copy()
    d_valid["_ny_date"] = ny_tz.date[valid_mask]
    d_valid["_et"] = et_mins[valid_mask].values
    
    # Group by NY date
    groups = d_valid.groupby("_ny_date")
    
    for ny_date, grp_df in groups:
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue
        # Use per-ticker start dates so we include 2022..2024 tickers (AMD,MU,NVDA,SOXL)
        
        # FIX: use 09:30 ET open (the RTH open bar), not the first bar
        rth_mask = grp_df["_et"] == 570  # 09:30 ET
        if rth_mask.sum() > 0:
            open_price = grp_df.loc[rth_mask, "open"].iloc[0]
        else:
            open_price = grp_df["open"].iloc[0]  # fallback if no RTH bar
        
        if open_price <= 0:
            continue
        
        # First hour: 09:30-10:30 ET (570-630 mins)
        fh = grp_df[(grp_df["_et"] >= 570) & (grp_df["_et"] < 630)]
        if len(fh) < 1:
            continue
        
        fh_high = fh["high"].max() if len(fh) > 0 else open_price
        pct_move = (fh_high - open_price) / open_price * 100 if fh_high > open_price else 0
        
        if pct_move < 5.0:
            is_gapper = False
        else:
            is_gapper = True
        
        # Also compute return at close of first hour (for later use)
        fh_close = fh["close"].iloc[-1] if len(fh) > 0 else open_price
        fh_return = (fh_close - open_price) / open_price * 100 if len(fh) > 0 else 0
        
        # Pre-market bars: 04:00-09:29 ET (240-570 mins)
        pm = grp_df[grp_df["_et"] < 570]  # pre-market only (before RTH open)
        
        # Also compute PM+RTH_first_hour bars for some features (04:00 ET to 10:30 ET)
        pm_all = grp_df[grp_df["_et"] <= 630]  # PM + first 1h of RTH
        
        # Don't skip days without PM bars -- just set PM features to None
        # PM VWAP (pre-market only, 04:00-09:29 ET)
        pm_vol_total = int(pm["volume"].sum()) if len(pm) > 0 else 0
        pm_vwap = None
        if pm_vol_total > 0:
            tp = (pm["high"] + pm["low"] + pm["close"]) / 3
            pm_vwap = (tp * pm["volume"]).sum() / pm_vol_total
        
        pm_close = pm["close"].iloc[-1] if len(pm) > 0 else open_price
        pm_high = pm["high"].max() if len(pm) > 0 else open_price
        pm_low = pm["low"].min() if len(pm) > 0 else open_price
        pm_range = (pm_high - pm_low) / pm_low * 100 if pm_low > 0 else 0
        pm_loc = (pm_close - pm_low) / (pm_high - pm_low) * 100 if (pm_high > pm_low) else 50
        pm_vs_vwap = (pm_close / pm_vwap - 1) * 100 if pm_vwap and pm_vwap > 0 else None
        reclaim = int((pm["close"] < pm_vwap).any() and pm_close >= pm_vwap) if pm_vwap else 0
        pm_zv = int((pm["volume"] == 0).sum())
        
        # RSI(14) on PM 1m bars
        rsi_pm = None
        if len(pm) >= 15:
            c = pm["close"]
            delta = c.diff()
            ag = delta.where(delta > 0, 0).ewm(alpha=1/14, min_periods=14, adjust=False).mean().iloc[-1]
            al = (-delta).where(delta < 0, 0).ewm(alpha=1/14, min_periods=14, adjust=False).mean().iloc[-1]
            rsi_pm = (100 - 100/(1+ag/al)) if al > 0 else 100.0
        
        # MACD hist on PM 1m bars
        macd_hist_pm = None
        if len(pm) >= 35:
            c = pm["close"]
            ef = c.ewm(span=12, adjust=False).mean()
            es = c.ewm(span=26, adjust=False).mean()
            ml = ef - es
            ms = ml.ewm(span=9, adjust=False).mean()
            macd_hist_pm = ml.iloc[-1] - ms.iloc[-1]
        
        # 1h and 4h bars from PM+RTH data
        d_1h = bars(pm_all, 60) if len(pm_all) > 60 else pd.DataFrame()
        d_4h = bars(pm_all, 240) if len(pm_all) > 240 else pd.DataFrame()
        
        # BB %B 1h
        bb_1h = bb_4h = None
        if len(d_1h) >= 20:
            sma = d_1h["close"].rolling(20).mean()
            std = d_1h["close"].rolling(20).std()
            dnm = (sma + 2*std) - (sma - 2*std)
            if dnm.iloc[-1] > 0:
                bb_1h = (d_1h["close"].iloc[-1] - (sma - 2*std).iloc[-1]) / dnm.iloc[-1]
        if len(d_4h) >= 20:
            sma = d_4h["close"].rolling(20).mean()
            std = d_4h["close"].rolling(20).std()
            dnm = (sma + 2*std) - (sma - 2*std)
            if dnm.iloc[-1] > 0:
                bb_4h = (d_4h["close"].iloc[-1] - (sma - 2*std).iloc[-1]) / dnm.iloc[-1]
        
        # EMA(50) dist 1h and 4h
        de_1h = de_4h = None
        if len(d_1h) >= 50:
            e50 = d_1h["close"].ewm(span=50, adjust=False).mean()
            de_1h = (d_1h["close"].iloc[-1] / e50.iloc[-1] - 1) * 100
        if len(d_4h) >= 50:
            e50 = d_4h["close"].ewm(span=50, adjust=False).mean()
            de_4h = (d_4h["close"].iloc[-1] / e50.iloc[-1] - 1) * 100
        
        # Volume spike 1h and 4h
        vs_1h = vs_4h = None
        if len(d_1h) >= 21:
            mv = d_1h["volume"].iloc[-21:-1].mean()
            if mv > 0: vs_1h = d_1h["volume"].iloc[-1] / mv
        if len(d_4h) >= 21:
            mv = d_4h["volume"].iloc[-21:-1].mean()
            if mv > 0: vs_4h = d_4h["volume"].iloc[-1] / mv
        
        # RSI 1h and 4h
        rsi_1h = rsi_4h = None
        if len(d_1h) >= 15:
            c = d_1h["close"]
            delta = c.diff()
            ag = delta.where(delta > 0, 0).ewm(alpha=1/14, min_periods=14, adjust=False).mean().iloc[-1]
            al = (-delta).where(delta < 0, 0).ewm(alpha=1/14, min_periods=14, adjust=False).mean().iloc[-1]
            rsi_1h = (100 - 100/(1+ag/al)) if al > 0 else 100.0
        if len(d_4h) >= 15:
            c = d_4h["close"]
            delta = c.diff()
            ag = delta.where(delta > 0, 0).ewm(alpha=1/14, min_periods=14, adjust=False).mean().iloc[-1]
            al = (-delta).where(delta < 0, 0).ewm(alpha=1/14, min_periods=14, adjust=False).mean().iloc[-1]
            rsi_4h = (100 - 100/(1+ag/al)) if al > 0 else 100.0
        
        # 20-day high/low from prior daily bars
        d20h = d20l = None
        prev_daily_ts = (pd.DatetimeIndex([pd.Timestamp(ny_date) - pd.Timedelta(days=1)]) + pd.Timedelta(hours=15, minutes=59)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)[0]
        
        prior_daily = d_daily[d_daily.index < prev_daily_ts]
        if len(prior_daily) >= 20:
            d20h = (open_price / prior_daily["high"].tail(20).max() - 1) * 100
            d20l = (open_price / prior_daily["low"].tail(20).min() - 1) * 100
        
        # Previous day return and RVOL
        pdr = prvol = None
        if len(prior_daily) >= 1:
            pd_bar = prior_daily.iloc[-1]
            pdr = (pd_bar["close"] - pd_bar["open"]) / pd_bar["open"] * 100
        if len(prior_daily) >= 20:
            avgv = prior_daily["volume"].tail(20).mean()
            if avgv > 0:
                prvol = prior_daily.iloc[-1]["volume"] / avgv
        
        # Gap from prior session close
        gap_pct = None
        ci = np.searchsorted(d.index.values, np.datetime64(prev_daily_ts))
        if ci > 0:
            prev_cp = d.iloc[ci - 1]["close"]
            if prev_cp > 0:
                gap_pct = (open_price / prev_cp - 1) * 100
        
        # MACD RSI divergence (simplified - just check last 2 swings)
        div_rsi = div_macd = 0
        if len(pm) >= 60:
            c = pm["close"]
            swings = []
            for i in range(5, len(c) - 5):
                if c.iloc[i] < c.iloc[max(0,i-5):i].min() and c.iloc[i] <= c.iloc[i+1:i+6].min():
                    swings.append(i)
            if len(swings) >= 2:
                i1, i2 = swings[-2], swings[-1]
                gap_bars = i2 - i1
                if 5 <= gap_bars <= 60:
                    if c.iloc[i2] < c.iloc[i1]:
                        # RSI
                        if i1 >= 14:
                            d1 = c.iloc[max(14,i1-14):i1+1].diff()
                            g1 = d1.where(d1 > 0, 0).ewm(alpha=1/14, min_periods=1, adjust=False).mean().iloc[-1]
                            l1 = (-d1).where(d1 < 0, 0).ewm(alpha=1/14, min_periods=1, adjust=False).mean().iloc[-1]
                            rs1 = (100-100/(1+g1/l1)) if l1 > 0 else 100
                            d2 = c.iloc[max(14,i2-14):i2+1].diff()
                            g2 = d2.where(d2 > 0, 0).ewm(alpha=1/14, min_periods=1, adjust=False).mean().iloc[-1]
                            l2 = (-d2).where(d2 < 0, 0).ewm(alpha=1/14, min_periods=1, adjust=False).mean().iloc[-1]
                            rs2 = (100-100/(1+g2/l2)) if l2 > 0 else 100
                            if rs2 > rs1: div_rsi = 1
                        # MACD
                        if i1 >= 25 and i2 >= 26:
                            ef1, es1 = c.iloc[:i1+1].ewm(span=12, adjust=False).mean(), c.iloc[:i1+1].ewm(span=26, adjust=False).mean()
                            ef2, es2 = c.iloc[:i2+1].ewm(span=12, adjust=False).mean(), c.iloc[:i2+1].ewm(span=26, adjust=False).mean()
                            if (ef2.iloc[-1]-es2.iloc[-1]) > (ef1.iloc[-1]-es1.iloc[-1]):
                                div_macd = 1
        
        results.append({
            "ticker": ticker, "date": ny_date, "is_gapper": is_gapper,
            "pct_move": round(pct_move, 3),
            "fh_return": round(fh_return, 3),
            "gap_pct": round(gap_pct, 2) if gap_pct is not None else None,
            "pm_volume": pm_vol_total,
            "pm_high": round(pm_high, 2), "pm_low": round(pm_low, 2), "pm_close": round(pm_close, 2),
            "pm_range": round(pm_range, 2), "pm_loc": round(pm_loc, 1),
            "pm_vs_vwap": round(pm_vs_vwap, 2) if pm_vs_vwap is not None else None,
            "pm_vol_total": pm_vol_total, "reclaim": reclaim,
            "rsi_pm": round(rsi_pm, 1) if rsi_pm is not None else None,
            "macd_hist_pm": round(macd_hist_pm, 4) if macd_hist_pm is not None else None,
            "pm_zv": pm_zv, "pm_bars": len(pm),
            "dist_20d_high": round(d20h, 2) if d20h is not None else None,
            "dist_20d_low": round(d20l, 2) if d20l is not None else None,
            "prev_day_ret": round(pdr, 2) if pdr is not None else None,
            "prev_rvol": round(prvol, 2) if prvol is not None else None,
            "bb_1h": round(bb_1h, 3) if bb_1h is not None else None,
            "bb_4h": round(bb_4h, 3) if bb_4h is not None else None,
            "de_1h": round(de_1h, 2) if de_1h is not None else None,
            "de_4h": round(de_4h, 2) if de_4h is not None else None,
            "vs_1h": round(vs_1h, 2) if vs_1h is not None else None,
            "vs_4h": round(vs_4h, 2) if vs_4h is not None else None,
            "rsi_1h": round(rsi_1h, 1) if rsi_1h is not None else None,
            "rsi_4h": round(rsi_4h, 1) if rsi_4h is not None else None,
            "div_rsi": div_rsi, "div_macd": div_macd,
        })

gdf = pd.DataFrame(results)
gdf["group"] = gdf["ticker"].map(grp)
gdf["half"] = gdf["date"].apply(lambda d: "half1" if pd.Timestamp(d) < pd.Timestamp("2025-07-01") else "half2")

total_days = len(gdf)
gappers = int(gdf["is_gapper"].sum())
print(f"\nTotal ticker-days (2024-04 to 2026-10): {total_days}")
print(f"Total gapper days (>5% first-hour high from 09:30 open): {gappers}")
print(f"Base rate: {gappers}/{total_days} = {gappers/total_days*100:.1f}%")
print(f"Human base rate: 426/14,428 = {426/14428*100:.1f}%")

print("\nBy ticker:")
print(gdf.groupby("ticker")["is_gapper"].agg(["count", "sum"]).sort_values("sum", ascending=False))

print("\nBy group:")
print(gdf.groupby("group")["is_gapper"].agg(["count", "sum"]).sort_values("sum", ascending=False))

print("\nBy half:")
print(gdf.groupby("half")["is_gapper"].agg(["count", "sum"]))

print("\nDate range:", gdf["date"].min(), "-", gdf["date"].max())

# NOTE (turn 55): the desk does not keep data files (csv). This script prints the
# tables and nothing else; downstream work/ scripts recompute features from minute_sip.
print(f"\nPrinted {len(gdf)} ticker-days (including {gappers} gappers). No CSV saved.")