"""
04_tradable.py - Vectorized tradable backtest on the best features.
Tests the strongest feature combinations from bucket analysis.
Buys at 06:30 PT open, sells at +5% or 07:30 PT. 0.2% round-trip.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

from backtests.minute_tools import bars, daily, pt_minutes, pt_date, et_minutes
import os

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

HALF1_END = pd.Timestamp("2025-07-01")

print("Loading data...")
all_data = {}
for t in TICKERS:
    path = f"{DATA_DIR}/{t}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    all_data[t] = df

print(f"Loaded {len(all_data)} tickers")

# Precompute daily bars
print("Computing daily bars...")
daily_cache = {}
for t, df in all_data.items():
    try:
        d = daily(df)
        if len(d) > 0:
            daily_cache[t] = d
    except:
        pass

# === Feature computation (fixed date grouping) ===
print("Computing features...")
all_records = []
debug_data = []

for t, df in all_data.items():
    g = grp(t)
    df = df.copy()
    
    # Create Pacific date column
    df["pt_date"] = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/Los_Angeles").date
    df["pt_min"] = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/Los_Angeles").hour * 60 + \
                   pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/Los_Angeles").minute
    
    # Group by date
    grouped = df.groupby("pt_date")
    
    for pd_name, day_df in grouped:
        if len(day_df) < 20:
            continue
        
        # Pre-market: 01:00-06:29 PT
        pm = day_df[(day_df["pt_min"] >= 60) & (day_df["pt_min"] < 390)].copy()
        # Open session: 06:30+ PT
        op = day_df[day_df["pt_min"] >= 390].copy()
        
        if len(pm) < 10 or len(op) < 2:
            continue
        
        last_price = pm["close"].iloc[-1]
        entry_price = op["open"].iloc[0]
        
        if entry_price <= 0 or last_price <= 0:
            continue
        
        # --- Pre-market VWAP ---
        pm_tp = (pm["high"] + pm["low"] + pm["close"]) / 3
        pm_cum_tp_vol = (pm_tp * pm["volume"]).cumsum()
        pm_cum_vol = pm["volume"].cumsum()
        
        pm_vwap_val = pm_cum_tp_vol.iloc[-1] / pm_cum_vol.iloc[-1] if pm_cum_vol.iloc[-1] > 0 else last_price
        pm_vs_vwap = (last_price / pm_vwap_val - 1) * 100
        
        # --- Pre-market range ---
        pm_high = pm["high"].max()
        pm_low = pm["low"].min()
        pm_range_pct = ((pm_high - pm_low) / pm_low) * 100 if pm_low > 0 else 0
        pm_loc_pct = ((last_price - pm_low) / (pm_high - pm_low) * 100) if (pm_high - pm_low) > 0 else 50
        
        # --- 1h bars (from the whole day including PM) ---
        try:
            h1 = bars(day_df, 60)
        except:
            h1 = pd.DataFrame()
        
        rsi_1h = 50.0
        bb_pctb = 0.5
        vs_1h = 1.0
        dist_20d_high = 0.0
        
        if len(h1) >= 15:
            closes = h1["close"]
            delta = closes.diff()
            gain = delta.clip(lower=0).rolling(14).mean()
            loss = (-delta.clip(upper=0)).rolling(14).mean()
            rs = gain / loss.replace(0, np.nan)
            rsi_val = (100 - 100 / (1 + rs)).iloc[-1]
            rsi_1h = rsi_val if not np.isnan(rsi_val) else 50.0
            
            # Bollinger %B
            sma20 = closes.rolling(20).mean()
            std20 = closes.rolling(20).std()
            if len(sma20) >= 20 and std20.iloc[-1] > 0 and sma20.iloc[-1] > 0:
                bb_pctb = (closes.iloc[-1] - sma20.iloc[-1]) / std20.iloc[-1]
            
            # Vol spike
            vmean = h1["volume"].rolling(20).mean()
            if len(vmean) >= 20 and vmean.iloc[-1] > 0:
                vs_1h = h1["volume"].iloc[-1] / vmean.iloc[-1]
            
            # Distance from 20d high
            try:
                dly = daily_cache.get(t)
                if dly is not None and len(dly) >= 20:
                    rhi = dly["high"].rolling(20).max()
                    if len(rhi) >= 1 and rhi.iloc[-1] > 0:
                        dist_20d_high = (last_price / rhi.iloc[-1] - 1) * 100
            except:
                pass
        
        # --- VWAP reclaim ---
        reclaim = 0
        if len(pm) >= 60:
            early_end = len(pm) - 60
            if early_end > 0:
                e_tp = (pm["high"].iloc[:early_end] + pm["low"].iloc[:early_end] + pm["close"].iloc[:early_end]) / 3
                e_cum_tp = (e_tp * pm["volume"].iloc[:early_end]).cumsum()
                e_cum_v = pm["volume"].iloc[:early_end].cumsum()
                if e_cum_v.iloc[-1] > 0:
                    e_vwap = e_cum_tp.iloc[-1] / e_cum_v.iloc[-1]
                    early_close_val = pm["close"].iloc[early_end-1] if early_end >= 1 else pm["close"].iloc[0]
                    late_close_val = pm["close"].iloc[-1]
                    reclaim = int(early_close_val < e_vwap and late_close_val > e_vwap)
        
        # --- Previous day RVOL ---
        prev_rvol = 1.0
        try:
            dly = daily_cache.get(t)
            if dly is not None and len(dly) >= 2:
                pd_vol = dly["volume"].iloc[-2]
                pd_mean = dly["volume"].rolling(20).mean().iloc[-2]
                if pd_mean > 0:
                    prev_rvol = pd_vol / pd_mean
        except:
            pass
        
        # --- First hour high from open session ---
        fh_bars = op.iloc[:60] if len(op) >= 60 else op
        fh_max = fh_bars["high"].max()
        
        all_records.append({
            "ticker": t, "group": g, "date": str(pd_name),
            "pm_vs_vwap": pm_vs_vwap, "pm_range": pm_range_pct, "pm_loc": pm_loc_pct,
            "rsi_1h": rsi_1h, "bb_1h": bb_pctb, "vs_1h": vs_1h,
            "dist_20d_high": dist_20d_high, "reclaim": reclaim, "prev_rvol": prev_rvol,
            "entry_price": entry_price, "fh_max": fh_max, "last_price": last_price,
        })

feat_df = pd.DataFrame(all_records)
print(f"Feature records: {len(feat_df)}")

# Check feature distributions
print("\n=== Feature distributions ===")
for col in ["pm_vs_vwap", "rsi_1h", "bb_1h", "vs_1h", "dist_20d_high", "reclaim"]:
    vals = feat_df[col].dropna()
    if len(vals) > 0:
        print(f"  {col}: min={vals.min():.2f}, max={vals.max():.2f}, "
              f"mean={vals.mean():.2f}, median={vals.median():.2f}")
        if col == "reclaim":
            print(f"    reclaim=1: {vals.sum()}")

# === Define strategies ===
print("\n=== Testing strategies ===")

strategies = [
    ("pm_vwap_pos", "PM price > VWAP (pm_vs_vwap > 0)",
     lambda r: r["pm_vs_vwap"] > 0),
    ("pm_vwap_gt1", "PM price > VWAP by 1%+ (pm_vs_vwap > 1)",
     lambda r: r["pm_vs_vwap"] > 1.0),
    ("pm_vwap_gt2", "PM price > VWAP by 2%+ (pm_vs_vwap > 2)",
     lambda r: r["pm_vs_vwap"] > 2.0),
    ("pm_vwap_rsi", "PM VWAP > 1% AND RSI(1h) > 55",
     lambda r: r["pm_vs_vwap"] > 1.0 and r["rsi_1h"] > 55),
    ("pm_vwap_bb", "PM VWAP > 1% AND BB(1h) %B > 0.8",
     lambda r: r["pm_vs_vwap"] > 1.0 and r["bb_1h"] > 0.8),
    ("pm_vwap_dist", "PM VWAP > 1% AND dist 20d high < -10%",
     lambda r: r["pm_vs_vwap"] > 1.0 and r["dist_20d_high"] < -10),
    ("pm_vwap_vs", "PM VWAP > 1% AND 1h vol spike > 2x",
     lambda r: r["pm_vs_vwap"] > 1.0 and r["vs_1h"] > 2),
    ("rsi_bb", "RSI(1h) > 60 AND BB(1h) %B > 0.6",
     lambda r: r["rsi_1h"] > 60 and r["bb_1h"] > 0.6),
    ("rsi_hi", "RSI(1h) > 65",
     lambda r: r["rsi_1h"] > 65),
    ("reclaim", "VWAP reclaim",
     lambda r: r["reclaim"] == 1),
    ("dist20d", "dist 20d high < -10%",
     lambda r: r["dist_20d_high"] < -10),
    ("dist20d_lo", "dist 20d high < -15%",
     lambda r: r["dist_20d_high"] < -15),
    ("bb_below", "BB(1h) %B < 0",
     lambda r: r["bb_1h"] < 0),
    ("bb_below_rsi", "BB(1h) %B < 0 AND RSI(1h) < 30",
     lambda r: r["bb_1h"] < 0 and r["rsi_1h"] < 30),
    ("pm_vwap_rsi50", "PM VWAP > 0.5% AND RSI(1h) > 50",
     lambda r: r["pm_vs_vwap"] > 0.5 and r["rsi_1h"] > 50),
    ("pm_vwap_rsi60", "PM VWAP > 0.5% AND RSI(1h) > 60",
     lambda r: r["pm_vs_vwap"] > 0.5 and r["rsi_1h"] > 60),
    ("pm_vwap_vs3", "PM VWAP > 0.5% AND 1h vol spike > 3x",
     lambda r: r["pm_vs_vwap"] > 0.5 and r["vs_1h"] > 3),
]

trade_rows = []

for strat_id, strat_name, fn in strategies:
    sig = feat_df[feat_df.apply(fn, axis=1)]
    
    if len(sig) == 0:
        print(f"{strat_id}: 0 signals")
        continue
    
    for idx_row, row in sig.iterrows():
        entry_price = row["entry_price"]
        fh_max = row["fh_max"]
        
        if entry_price <= 0 or fh_max <= 0:
            continue
        
        if fh_max >= entry_price * 1.05:
            sell_price = entry_price * 1.05
            hit_5pct = True
        else:
            sell_price = fh_max
            hit_5pct = False
        
        net_ret = (sell_price / entry_price - 1) * 100 - 0.2
        
        trade_rows.append({
            "ticker": row["ticker"], "group": row["group"],
            "date": row["date"], "strategy": strat_id,
            "entry_price": entry_price, "exit_price": sell_price,
            "gross_return": (sell_price / entry_price - 1) * 100,
            "net_return": net_ret, "hit_5pct": hit_5pct,
        })

trades_df = pd.DataFrame(trade_rows)
print(f"\nTotal trades: {len(trades_df)}")

if len(trades_df) > 0:
    for strat_id, strat_name in strategies:
        sub = trades_df[trades_df["strategy"] == strat_id]
        if len(sub) == 0:
            continue
        
        print(f"\n=== {strat_id}: {strat_name} ===")
        print(f"  Total: {len(sub)} trades, avg_net={sub['net_return'].mean():.2f}%, hit5%={sub['hit_5pct'].mean()*100:.1f}%")
        
        for g in ["SOXL", "HighVol", "MegaCap"]:
            gsub = sub[sub["group"] == g]
            if len(gsub) == 0:
                continue
            
            for h, label in [("half1", "Half 1 (2024-04..2025-06)"), ("half2", "Half 2 (2025-07..2026-10)")]:
                if h == "half1":
                    hsub = gsub[pd.to_datetime(gsub["date"]) < HALF1_END]
                else:
                    hsub = gsub[pd.to_datetime(gsub["date"]) >= HALF1_END]
                
                if len(hsub) < 5:
                    print(f"    {g}/{label}: n={len(hsub)} (too few)")
                    continue
                
                avg_ret = hsub["net_return"].mean()
                hit_rate = hsub["hit_5pct"].mean() * 100
                med_ret = hsub["net_return"].median()
                
                if len(hsub["net_return"]) > 1:
                    t_stat, p_val = stats.ttest_1samp(hsub["net_return"].values, 0)
                else:
                    t_stat, p_val = 0, 1
                
                print(f"    {g}/{label}: n={len(hsub)}, avg_net={avg_ret:.2f}%, hit5%={hit_rate:.1f}%, "
                      f"median={med_ret:.2f}%, t={t_stat:.2f}, p={p_val:.4f}")

trades_df.to_csv("/workspace/ensembles/premarket_movers/work/trades_all.csv", index=False)
print("\nTrades saved to ensembles/premarket_movers/work/trades_all.csv")