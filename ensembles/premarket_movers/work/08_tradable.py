"""
08_tradable.py - Step 8: Tradable test of combined pre-market features.
Vectorized EMA, groupby iteration, no per-day scanning.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import os, warnings
warnings.filterwarnings("ignore")

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

# Vectorized EMA computation
def ema_array(closes, span):
    """Compute EMA(50) running from left to right."""
    n = len(closes)
    result = np.empty(n, dtype=np.float64)
    if n == 0:
        return result
    result[0] = closes[0]
    mult = 2.0 / (span + 1)
    for i in range(1, n):
        result[i] = closes[i] * mult + result[i-1] * (1.0 - mult)
    return result

print("Loading data...")
records = []

for t in TICKERS:
    path = f"{DATA_DIR}/{t}_1m.csv"
    if not os.path.exists(path):
        continue
    
    df = pd.read_csv(path, parse_dates=["timestamp"])
    df.set_index("timestamp", inplace=True)
    df = df.sort_index()
    g = grp(t)
    
    dti = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/Los_Angeles")
    df = df.copy()
    df["pt_date"] = dti.date
    df["pt_min"] = dti.hour * 60 + dti.minute
    
    date_list = sorted(set(df["pt_date"]))
    n_days = len(date_list)
    date_to_idx = {d: i for i, d in enumerate(date_list)}
    
    # === PM volume per day (fast: groupby) ===
    pm_day = df.groupby("pt_date")["volume"].sum().reindex(date_list, fill_value=0)
    pm_vols = pm_day.values
    
    # === EMA(50) on 1h and 4h RTH bars ===
    de1h_arr = np.full(n_days, np.nan)
    de4h_arr = np.full(n_days, np.nan)
    
    rth_df = df[(df["pt_min"] >= 450) & (df["pt_min"] < 960)].copy()
    
    if len(rth_df) > 0:
        rth_df["_idx"] = rth_df["pt_date"].map(date_to_idx).astype(int)
        
        # 1h bars: resample full RTH to 1h
        h1 = rth_df.resample("60min").agg({
            "close": "last", "_idx": "first"
        }).dropna(subset=["close"]).reset_index(drop=True)
        
        if len(h1) >= 50:
            closes1 = h1["close"].values.astype(np.float64)
            emas1 = ema_array(closes1, 50)
            day_ids1 = h1["_idx"].values
            
            # For each day, the last 1h bar index
            # Use cummax trick: for each bar, track the day_idx so far
            # Then group by day to find max bar index per day
            # Simpler: iterate through bars, track max per day
            last_bar_per_day1 = {}
            for k in range(len(h1)):
                di = int(day_ids1[k])
                if 0 <= di < n_days:
                    last_bar_per_day1[di] = k
            
            # Last RTH close per day
            rth_close_last = rth_df.groupby("_idx")["close"].last()
            
            for di, bc in last_bar_per_day1.items():
                if 0 <= bc < len(emas1) and emas1[bc] > 0:
                    if di in rth_close_last.index:
                        pc = rth_close_last[di]
                        de1h_arr[di] = (pc / emas1[bc] - 1) * 100
        
        # 4h bars
        h4 = rth_df.resample("240min").agg({
            "close": "last", "_idx": "first"
        }).dropna(subset=["close"]).reset_index(drop=True)
        
        if len(h4) >= 50:
            closes4 = h4["close"].values.astype(np.float64)
            emas4 = ema_array(closes4, 50)
            day_ids4 = h4["_idx"].values
            
            last_bar_per_day4 = {}
            for k in range(len(h4)):
                di = int(day_ids4[k])
                if 0 <= di < n_days:
                    last_bar_per_day4[di] = k
            
            for di, bc in last_bar_per_day4.items():
                if 0 <= bc < len(emas4) and emas4[bc] > 0:
                    if di in rth_close_last.index:
                        pc = rth_close_last[di]
                        de4h_arr[di] = (pc / emas4[bc] - 1) * 100
    
    if t in ["SOXL", "SPY", "QQQ", "NVDA", "AMD"]:
        print(f"  {t}: EMA1h valid={int(np.sum(~np.isnan(de1h_arr)))}/{n_days}, EMA4h valid={int(np.sum(~np.isnan(de4h_arr)))}/{n_days}")
    
    # === PM features + tradable per day using groupby iteration ===
    for day_name, day_df in df.groupby("pt_date", sort=True):
        dt = pd.Timestamp(day_name)
        i = date_to_idx[day_name]
        half = "half1" if dt < pd.Timestamp("2025-07-01") else "half2"
        
        # PM bars
        pm = day_df[(day_df["pt_min"] >= 60) & (day_df["pt_min"] < 390)]
        if len(pm) < 5:
            continue
        
        pm_high = pm["high"].max()
        pm_low = pm["low"].min()
        pm_close = pm["close"].iloc[-1]
        pm_volume = pm["volume"].sum()
        
        if pm_low <= 0:
            continue
        
        pm_range_pct = (pm_high - pm_low) / pm_low
        
        # PM VWAP (bars with volume > 0)
        pos = pm["volume"] > 0
        if pos.sum() > 0:
            tp = (pm["high"].loc[pos] + pm["low"].loc[pos] + pm["close"].loc[pos]) / 3
            vol = pm["volume"].loc[pos]
            pm_vwap_dist = (pm_close / ((tp*vol).sum()/vol.sum()) - 1) * 100
        else:
            pm_vwap_dist = np.nan
        
        # Vol ratio
        if i >= 20:
            ma20 = np.mean(pm_vols[i-20:i])
        else:
            ma20 = np.mean(pm_vols[:i]) if i > 0 else 0
        vol_ratio = pm_volume / ma20 if ma20 > 0 else 1.0
        
        vol_gt_200 = 1 if vol_ratio > 2.0 else 0
        pm_range_gt_3 = 1 if pm_range_pct > 0.03 else 0
        
        de1h = de1h_arr[i]
        de4h = de4h_arr[i]
        
        ema1h_rule = 0
        if g == "HighVol" and not np.isnan(de1h) and de1h >= -10 and de1h < -5:
            ema1h_rule = 1
        ema4h_rule = 0
        if g == "HighVol" and not np.isnan(de4h) and de4h >= -20 and de4h < -10:
            ema4h_rule = 1
        pm_vwap_rule = 0
        if g == "HighVol" and not np.isnan(pm_vwap_dist) and pm_vwap_dist >= 1:
            pm_vwap_rule = 1
        
        # Tradable: entry at 06:30 PT open, exit at +5% or 07:30 PT
        open_bars = day_df[day_df["pt_min"] >= 390]
        if len(open_bars) < 5:
            continue
        
        entry_price = open_bars["open"].iloc[0]
        if entry_price <= 0:
            continue
        
        closes = open_bars["close"].values
        pt_mins = open_bars["pt_min"].values
        target = entry_price * 1.05
        
        exit_signal = (closes >= target) | (pt_mins >= 450)
        
        if exit_signal.any():
            first_exit = np.argmax(exit_signal)
            exit_price = closes[first_exit]
        else:
            exit_price = closes[-1]
        
        if exit_price <= 0:
            continue
        
        ret_pct = (exit_price / entry_price - 1) * 100 - 0.2
        
        combined = vol_gt_200 & pm_range_gt_3
        combined_ema = vol_gt_200 & pm_range_gt_3 & ema1h_rule
        combined_4h = vol_gt_200 & pm_range_gt_3 & ema4h_rule
        combined_vwap = vol_gt_200 & pm_range_gt_3 & pm_vwap_rule
        combined_both = vol_gt_200 & pm_range_gt_3 & ema1h_rule & ema4h_rule
        
        records.append({
            "ticker": t, "group": g, "date": str(dt.date()), "half": half,
            "vol_gt_200": vol_gt_200, "pm_range_gt_3": pm_range_gt_3,
            "combined": combined, "combined_ema": combined_ema,
            "combined_4h": combined_4h, "combined_vwap": combined_vwap,
            "combined_both": combined_both,
            "vol_only": vol_gt_200, "range_only": pm_range_gt_3,
            "de1h": de1h, "de4h": de4h, "pm_vwap_dist": pm_vwap_dist,
            "vol_ratio": vol_ratio, "pm_range_pct": pm_range_pct,
            "entry_price": entry_price, "exit_price": exit_price,
            "exit_ret": ret_pct,
        })

feat = pd.DataFrame(records)
print(f"\nTotal records: {len(feat)}")
if len(feat) > 0:
    print(f"Date range: {feat['date'].min()} - {feat['date'].max()}")
    print(f"Half1: {len(feat[feat['half']=='half1'])}, Half2: {len(feat[feat['half']=='half2'])}")

def t_stat(values):
    s = np.asarray(values, dtype=float)
    s = s[~np.isnan(s)]
    if len(s) < 10:
        return np.nan
    m = np.mean(s)
    sd = np.std(s, ddof=1)
    if sd == 0:
        return np.nan
    return m / (sd / np.sqrt(len(s)))

print("\n" + "="*130)
print("TRADABLE TEST: Mean return and t-stat per rule, per half")
print("="*130)
print(f"{'Rule':<65} {'Half':>5} {'N':>5} {'Mean%':>8} {'t':>8} {'Pass':>5}")
print("-" * 130)

rules = {
    "vol_only": "PM vol > 200% MA20",
    "range_only": "PM range > 3%",
    "combined": "PM vol>200% & PM range>3%",
    "combined_ema": "PM vol>200% & PM range>3% & 1h EMA(50) [-10,-5)",
    "combined_4h": "PM vol>200% & PM range>3% & 4h EMA(50) [-20,-10)",
    "combined_vwap": "PM vol>200% & PM range>3% & PM VWAP >= 1%",
    "combined_both": "PM vol>200% & PM range>3% & 1h&4h EMA filters",
}

for rule_name, rule_desc in rules.items():
    sub = feat[feat[rule_name] == 1]
    
    for half_label in ["half1", "half2"]:
        hsub = sub[sub["half"] == half_label]
        n = len(hsub)
        if n < 10:
            print(f"{rule_desc:<65} {half_label:>5} n={n:<5} (too few)")
            continue
        
        returns = hsub["exit_ret"].values
        mean_ret = np.nanmean(returns)
        t_val = t_stat(returns)
        pass_str = "PASS" if t_val is not None and t_val > 3.0 else "fail"
        print(f"{rule_desc:<65} {half_label:>5} n={n:>5} mean={mean_ret:>7.2f}% t={t_val:>7.2f} {pass_str}")

    n = len(sub)
    if n >= 10:
        returns = sub["exit_ret"].values
        mean_ret = np.nanmean(returns)
        t_val = t_stat(returns)
        print(f"{rule_desc:<65} {'all':>5} n={n:>5} mean={mean_ret:>7.2f}% t={t_val:>7.2f}")

print("\n" + "="*130)
print("PER-GROUP: Combined rule (vol>200% & range>3%)")
print("="*130)
print(f"{'Group':>8} {'Half':>5} {'N':>5} {'Mean%':>8} {'t':>8} {'Pass':>5}")
print("-" * 130)

sub_all = feat[feat["combined"] == 1]
for group_name in ["SOXL", "HighVol", "MegaCap", "All"]:
    sub = sub_all.copy()
    if group_name != "All":
        sub = sub[sub["group"] == group_name]
    
    if len(sub) < 10:
        continue
    
    for half_label in ["half1", "half2"]:
        hsub = sub[sub["half"] == half_label]
        n = len(hsub)
        if n < 10:
            continue
        
        returns = hsub["exit_ret"].values
        mean_ret = np.nanmean(returns)
        t_val = t_stat(returns)
        pass_str = "PASS" if t_val is not None and t_val > 3.0 else "fail"
        hit5p = (hsub["exit_ret"] >= 4.8).sum()
        print(f"  {group_name:>8} {half_label:>5} n={n:>5} mean={mean_ret:>7.2f}% t={t_val:>7.2f} {pass_str} hit5%={hit5p/n*100:.0f}%")

print("\n" + "="*130)
print("PER-TICKER: Combined rule")
print("="*130)
print(f"{'Ticker':>6} {'Group':>8} {'Half':>5} {'N':>5} {'Mean%':>8} {'t':>8}")
print("-" * 130)

for ticker in TICKERS:
    tsub = sub_all[sub_all["ticker"] == ticker]
    if len(tsub) < 5:
        continue
    for half_label in ["half1", "half2"]:
        hsub = tsub[tsub["half"] == half_label]
        n = len(hsub)
        if n < 5:
            continue
        returns = hsub["exit_ret"].values
        mean_ret = np.nanmean(returns)
        t_val = t_stat(returns)
        g = grp(ticker)
        print(f"  {ticker:>6} {g:>8} {half_label:>5} n={n:>5} mean={mean_ret:>7.2f}% t={t_val:>7.2f}")

feat.to_csv("ensembles/premarket_movers/work/step8_tradable_features.csv", index=False)
print(f"\nDone. {len(feat)} records saved.")