"""
03_measure_divergence.py - Step 3: RSI and MACD divergence in last PM hour.
Divergence as rustish: swing lows 5 bars strict left, 1 confirm bar, 5-60 bars apart.
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

gdf = pd.read_csv("/workspace/ensembles/premarket_movers/work/gapper_days.csv")
print(f"Loaded {len(gdf)} ticker-days from Step 1")

def rsi_scalar(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = (-delta).where(delta < 0, 0.0)
    ag = gain.ewm(alpha=1.0/period, min_periods=period, adjust=False).mean().iloc[-1]
    al = loss.ewm(alpha=1.0/period, min_periods=period, adjust=False).mean().iloc[-1]
    if al <= 0:
        return 100.0
    return float(100.0 - 100.0 / (1.0 + ag / al))

def find_swing_lows(close, window=5, look_ahead=5):
    n = len(close)
    swings = []
    for i in range(window, n - look_ahead):
        left = close[max(0,i-window):i]
        right = close[i+1:min(n, i+look_ahead+1)]
        if close.iloc[i] < left.min() and close.iloc[i] <= right.min():
            if i + 1 < n and close.iloc[i+1] > close.iloc[i]:
                swings.append(i)
    return swings

def detect_rsi_div(close, period=14):
    if len(close) < 70:
        return 0
    swings = find_swing_lows(close)
    if len(swings) < 2:
        return 0
    i1, i2 = swings[-2], swings[-1]
    if i2 - i1 < 5 or i2 - i1 > 60:
        return 0
    if i1 < period:
        return 0
    price_lower = close.iloc[i2] < close.iloc[i1]
    rsi1 = rsi_scalar(close.iloc[:i1+1], period)
    rsi2 = rsi_scalar(close.iloc[:i2+1], period)
    if price_lower and rsi2 > rsi1:
        return 1
    return 0

def detect_macd_div(close):
    if len(close) < 70:
        return 0
    ef = close.ewm(span=12, adjust=False).mean()
    es = close.ewm(span=26, adjust=False).mean()
    ml = (ef - es).values
    swings = find_swing_lows(close)
    if len(swings) < 2:
        return 0
    i1, i2 = swings[-2], swings[-1]
    if i2 - i1 < 5 or i2 - i1 > 60:
        return 0
    if i1 < 25 or i2 < 26:
        return 0
    price_lower = close.iloc[i2] < close.iloc[i1]
    if price_lower and float(ml[i2]) > float(ml[i1]):
        return 1
    return 0

results = []
for ticker in TICKERS:
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv",
                    parse_dates=["timestamp"],
                    usecols=["timestamp","open","high","low","close","volume"])
    d = d.set_index("timestamp").sort_index()
    
    utc_idx = pd.DatetimeIndex(d.index).tz_localize("UTC")
    et_idx = utc_idx.tz_convert("America/New_York")
    et_mins = et_idx.hour * 60 + et_idx.minute
    
    valid = (et_mins >= 240) & (et_mins < 960)
    d2 = d[valid].copy()
    d2["_date"] = et_idx[valid].date
    d2["_et"] = et_mins.values[valid]
    
    pm = d2[d2["_et"] < 570].copy()
    if len(pm) < 60:
        continue
    
    pm_sorted = pm.sort_index()
    last_hour_1m = pm_sorted.tail(60)
    
    # Use last 300 bars (~5h) for swing context, then check divergence at last PM hour
    pm_full = pm_sorted.tail(300)
    
    # Resample to 5m for 5m divergence
    pm_5m = pm_sorted.resample('5min').agg({
        'open':'first','high':'max','low':'min','close':'last','volume':'sum'
    }).dropna()
    
    tg = gdf[gdf["ticker"] == ticker]
    
    for ny_date in sorted(pm["_date"].unique()):
        is_gap = False
        try:
            row = tg[tg["date"] == pd.Timestamp(ny_date).date()]
            if len(row) > 0:
                is_gap = row["is_gapper"].values[0]
        except:
            pass
        
        # Divergence on 1m bars (full PM window for swing context)
        div_rsi_1m = detect_rsi_div(pm_full["close"])
        div_macd_1m = detect_macd_div(pm_full["close"])
        
        # Divergence on 5m bars
        div_rsi_5m = 0
        div_macd_5m = 0
        if len(pm_5m) >= 70:
            div_rsi_5m = detect_rsi_div(pm_5m["close"])
            div_macd_5m = detect_macd_div(pm_5m["close"])
        
        results.append({
            "ticker": ticker,
            "date": pd.Timestamp(ny_date).date(),
            "is_gapper": is_gap,
            "div_rsi_1m": div_rsi_1m,
            "div_macd_1m": div_macd_1m,
            "div_rsi_5m": div_rsi_5m,
            "div_macd_5m": div_macd_5m,
        })

rdf = pd.DataFrame(results)
rdf["half"] = np.where(pd.to_datetime(rdf["date"]) < pd.Timestamp("2025-07-01"), "half1", "half2")
print(f"Computed {len(rdf)} rows")

# Results
print("\n=== RSI Divergence 1m ===")
for b in [0,1]:
    sub = rdf[rdf["div_rsi_1m"]==b]
    if len(sub)>0:
        print(f"  div_rsi_1m={b}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")

print("\n=== MACD Divergence 1m ===")
for b in [0,1]:
    sub = rdf[rdf["div_macd_1m"]==b]
    if len(sub)>0:
        print(f"  div_macd_1m={b}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")

print("\n=== RSI Divergence 5m ===")
for b in [0,1]:
    sub = rdf[rdf["div_rsi_5m"]==b]
    if len(sub)>0:
        print(f"  div_rsi_5m={b}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")

print("\n=== MACD Divergence 5m ===")
for b in [0,1]:
    sub = rdf[rdf["div_macd_5m"]==b]
    if len(sub)>0:
        print(f"  div_macd_5m={b}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")

# Combined any divergence 1m
rdf["any_div_1m"] = rdf["div_rsi_1m"].astype(bool) | rdf["div_macd_1m"].astype(bool)
print("\n=== Any Divergence 1m ===")
for b in [False, True]:
    sub = rdf[rdf["any_div_1m"]==b]
    if len(sub)>0:
        print(f"  any_div_1m={b}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")

# RSI div by half
print("\n=== RSI div 1m by half ===")
sub = rdf[rdf["div_rsi_1m"]==1]
h1 = sub[sub["half"]=="half1"]
h2 = sub[sub["half"]=="half2"]
print(f"  H1: n={len(h1)}, gappers={h1['is_gapper'].sum()}, rate={h1['is_gapper'].mean()*100:.1f}%")
print(f"  H2: n={len(h2)}, gappers={h2['is_gapper'].sum()}, rate={h2['is_gapper'].mean()*100:.1f}%")

# MACD div by half
print("\n=== MACD div 1m by half ===")
sub = rdf[rdf["div_macd_1m"]==1]
h1 = sub[sub["half"]=="half1"]
h2 = sub[sub["half"]=="half2"]
print(f"  H1: n={len(h1)}, gappers={h1['is_gapper'].sum()}, rate={h1['is_gapper'].mean()*100:.1f}%")
print(f"  H2: n={len(h2)}, gappers={h2['is_gapper'].sum()}, rate={h2['is_gapper'].mean()*100:.1f}%")

# Divergence + PM range > 3%
print("\n=== RSI div 1m + PM range > 3% ===")
sm = pd.read_csv("/workspace/ensembles/premarket_movers/work/step2_premarket_features.csv")
rdf2 = rdf.merge(sm[["ticker","date","pm_range","pm_vol_ratio"]], on=["ticker","date"], how="left")
for half in ["half1","half2"]:
    sub = rdf2[(rdf2["half"]==half) & (rdf2["div_rsi_1m"]==1) & (rdf2["pm_range"].notna()) & (rdf2["pm_range"]>3)]
    if len(sub)>0:
        print(f"  {half}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")
    else:
        print(f"  {half}: no data")

# RSI div + PM vol > 2x
print("\n=== RSI div 1m + PM vol > 2x ===")
for half in ["half1","half2"]:
    sub = rdf2[(rdf2["half"]==half) & (rdf2["div_rsi_1m"]==1) & (rdf2["pm_vol_ratio"].notna()) & (rdf2["pm_vol_ratio"]>2)]
    if len(sub)>0:
        print(f"  {half}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")
    else:
        print(f"  {half}: no data")

# By group
def grp(t):
    if t=="SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

rdf2["group"] = rdf2["ticker"].map(grp)

print("\n=== RSI div 1m by group ===")
for half in ["half1","half2"]:
    print(f"\n  {half}:")
    for g in ["SOXL","HighVol","MegaCap"]:
        sub = rdf2[(rdf2["half"]==half) & (rdf2["group"]==g) & (rdf2["div_rsi_1m"]==1)]
        if len(sub)>0:
            print(f"    {g}: n={len(sub)}, gappers={sub['is_gapper'].sum()}, rate={sub['is_gapper'].mean()*100:.1f}%")
        else:
            print(f"    {g}: n=0")

rdf2.to_csv("/workspace/ensembles/premarket_movers/work/step3_divergence.csv", index=False)
print(f"\nSaved {len(rdf2)} rows")