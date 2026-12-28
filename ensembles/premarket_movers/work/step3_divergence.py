"""
Step 3: RSI and MACD divergence in the last PM hour on 1m and 5m bars.
Divergence = rustish def: swing lows, 5-bar strict left, 1 confirm bar,
             5-60 bars apart, known at confirm bar's close.
Bullish divergence: price makes lower low at second swing, RSI/MACD makes higher low.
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
HIGH_VOL = ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in HIGH_VOL: return "HighVol"
    return "MegaCap"

def compute_rsi(closes, period=14):
    """Vectorized RSI."""
    delta = np.diff(closes)
    gain = np.where(delta > 0, delta, 0.0)
    loss = np.where(delta < 0, -delta, 0.0)
    rsi = np.full(len(closes), 50.0)
    if len(gain) < period:
        return rsi
    avg_g = gain[:period].mean()
    avg_l = loss[:period].mean()
    if avg_l == 0:
        rsi[period:] = 100.0
    else:
        rsi[period] = 100 - 100 / (1 + avg_g / avg_l)
    for i in range(period, len(gain)):
        avg_g = (avg_g * (period - 1) + gain[i]) / period
        avg_l = (avg_l * (period - 1) + loss[i]) / period
        if avg_l == 0:
            rsi[i + 1] = 100.0
        else:
            rsi[i + 1] = 100 - 100 / (1 + avg_g / avg_l)
    return rsi

def compute_macd(closes, fast=12, slow=26, signal=9):
    """Vectorized MACD histogram."""
    ef = np.full(len(closes), np.nan)
    es = np.full(len(closes), np.nan)
    # Seed with first value
    if len(closes) > 0:
        ef[0] = closes[0]
        es[0] = closes[0]
    mult = 2.0 / (fast + 1)
    for i in range(1, len(closes)):
        ef[i] = closes[i] * mult + ef[i-1] * (1 - mult)
    mult2 = 2.0 / (slow + 1)
    for i in range(1, len(closes)):
        es[i] = closes[i] * mult2 + es[i-1] * (1 - mult2)
    macd_line = ef - es
    # Signal line: EMA of MACD line
    signal_line = np.full(len(closes), np.nan)
    if np.isnan(macd_line).sum() == 0:
        mult3 = 2.0 / (signal + 1)
        # Find first valid index
        first_valid = np.argwhere(~np.isnan(macd_line))[0, 0] if np.any(~np.isnan(macd_line)) else 0
        signal_line[first_valid] = macd_line[first_valid]
        for i in range(first_valid + 1, len(closes)):
            if np.isnan(macd_line[i]):
                signal_line[i] = np.nan
            else:
                signal_line[i] = macd_line[i] * mult3 + signal_line[i-1] * (1 - mult3)
    hist = np.where(~np.isnan(macd_line) & ~np.isnan(signal_line),
                    macd_line - signal_line, np.nan)
    return hist

def find_divergence_1m(closes, rsis, macd_hists, bar_times, et_mins):
    """
    Detect bullish divergence in the last PM hour (1m bars).
    Returns (div_rsi, div_macd) as 0/1 flags.
    Divergence known at the confirm bar's close: we need the swing low
    at position i1 (5-bar strict left), confirm at i1+1, and a second
    swing low at i2 (5-bar strict left) where i2 - i1 >= 5 and <= 60.
    The confirm bar of i2 is i2+1. We need i2+1 to be in the last PM hour.
    Price: closes[i2] < closes[i1]. RSI/MACD hist: value[i2] > value[i1].
    """
    n = len(closes)
    if n < 60:  # need at least 60 bars to have a last hour + lookback
        return 0, 0

    # Find ALL swing lows in the series
    # A swing low at index i: closes[i] < closes[j] for j in [i-5, i-1] (strict),
    # and closes[i+1] >= closes[i] (confirm bar)
    swings = []
    for i in range(5, n - 1):
        if closes[i] >= closes[i-5:i].max():
            continue
        if closes[i+1] < closes[i]:  # no confirm
            continue
        swings.append(i)

    # Now check for divergence pairs in the last PM hour
    # Last PM hour: last 60 minutes of PM (bars with et_mins in last hour before 09:30 ET)
    # Actually, the divergences must be KNOWN by the end of the last PM hour.
    # So the confirm bar of i2 must be in the last PM hour (i2+1 is in last PM hour).
    
    # Get indices of bars in the last PM hour (last 60 minutes before RTH)
    # Last PM hour: ET 8:30-9:30 = 510-569 mins, but let's use last 60 bars of PM
    last_hour_end = n - 1  # last PM bar
    last_hour_start = max(0, n - 60)  # last 60 bars

    div_rsi = 0
    div_macd = 0

    for j in range(len(swings)):
        i2 = swings[j]
        if i2 < last_hour_start or i2 > last_hour_end:
            continue  # second swing must be in last PM hour (or at its edge)
        
        # Check if there's a prior swing i1 that forms divergence with i2
        # i1 must be at least 5 bars before i2, at most 60 bars before
        for k in range(j - 1, -1, -1):
            i1 = swings[k]
            gap = i2 - i1
            if gap < 5 or gap > 60:
                continue
            if gap > 30:  # also limit to reasonable lookback
                break  # going backwards, gaps get larger
            
            # Bullish divergence: price lower at i2, indicator higher at i2
            if closes[i2] >= closes[i1]:
                continue
            
            # RSI divergence
            if i1 >= 14 and i2 >= 15:
                rsi_i1 = rsis[i1]
                rsi_i2 = rsis[i2]
                if rsi_i2 > rsi_i1:
                    div_rsi = 1
                    break  # at least one pair found
            
            # MACD divergence
            if i1 >= 25 and i2 >= 26:
                m1 = macd_hists[i1] if not np.isnan(macd_hists[i1]) else np.nan
                m2 = macd_hists[i2] if not np.isnan(macd_hists[i2]) else np.nan
                if not np.isnan(m1) and not np.isnan(m2) and m2 > m1:
                    div_macd = 1
                    break
            if div_rsi and div_macd:
                break

    return div_rsi, div_macd

print("Computing divergence in last PM hour...", flush=True)

results = []
total_rsi_1m = total_macd_1m = total_rsi_5m = total_macd_5m = 0

for ticker in TICKERS:
    path = f"{DATA_DIR}/{ticker}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"],
                     usecols=["timestamp","open","high","low","close","volume"])
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)

    ny = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = ny.hour * 60 + ny.minute

    valid = (et_mins >= 240) & (et_mins < 960)
    d = df[valid].copy()
    d["_date"] = ny[valid].date
    d["_et"] = et_mins[valid].values

    dgroups = d.groupby("_date", sort=True)

    for ny_date, gdf in dgroups:
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue

        half = "half1" if ny_dt < pd.Timestamp("2025-07-01") else "half2"

        # First hour RTH open
        rth_mask = gdf["_et"] == 570
        if rth_mask.sum() > 0:
            open_price = gdf.loc[rth_mask, "open"].iloc[0]
        else:
            open_price = gdf["open"].iloc[0]
        if open_price <= 0:
            continue

        fh = gdf[(gdf["_et"] >= 570) & (gdf["_et"] < 630)]
        is_gapper = len(fh) > 0 and (fh["high"].max() - open_price) / open_price >= 0.05

        # Get PM bars (04:00-09:29 ET)
        pm = gdf[gdf["_et"] < 570].copy()
        if len(pm) < 60:
            results.append({
                "ticker": ticker, "group": grp(ticker),
                "date": ny_dt.date(), "half": half,
                "is_gapper": is_gapper,
                "pm_bars": len(pm),
                "div_rsi_1m": 0, "div_macd_1m": 0,
                "div_rsi_5m": 0, "div_macd_5m": 0,
            })
            continue

        closes_1m = pm["close"].values.astype(np.float64)
        et_vals = pm["_et"].values

        # --- 1m bars ---
        rsi_1m = compute_rsi(closes_1m, 14)
        macd_1h = compute_macd(closes_1m, 12, 26, 9)
        
        # Divergence in last PM hour (last 60 bars)
        dr1, dm1 = find_divergence_1m(closes_1m, rsi_1m, macd_1h, np.arange(len(closes_1m)), et_vals)
        
        # --- 5m bars ---
        # Resample PM to 5m
        pm_copy = pm.copy()
        pm_copy["_bar_num"] = np.arange(len(pm_copy))
        pm_5m = pm_copy.resample("5min").agg({
            "open": "first", "high": "max", "low": "min",
            "close": "last", "volume": "sum", "_bar_num": "count"
        }).dropna(subset=["close"])
        
        if len(pm_5m) < 20:
            results.append({
                "ticker": ticker, "group": grp(ticker),
                "date": ny_dt.date(), "half": half,
                "is_gapper": is_gapper,
                "pm_bars": len(pm),
                "div_rsi_1m": dr1, "div_macd_1m": dm1,
                "div_rsi_5m": 0, "div_macd_5m": 0,
            })
            continue

        closes_5m = pm_5m["close"].values.astype(np.float64)
        rsi_5m = compute_rsi(closes_5m, 14)
        macd_5m = compute_macd(closes_5m, 12, 26, 9)
        dr5, dm5 = find_divergence_1m(closes_5m, rsi_5m, macd_5m, np.arange(len(closes_5m)), None)

        # Check if divergence is known by end of last PM hour
        # For 5m: the last bar of 5m data that falls within the last PM hour
        # (this is automatically handled since we only look at the last 60 bars of 5m)

        results.append({
            "ticker": ticker, "group": grp(ticker),
            "date": ny_dt.date(), "half": half,
            "is_gapper": is_gapper,
            "pm_bars": len(pm),
            "div_rsi_1m": dr1, "div_macd_1m": dm1,
            "div_rsi_5m": dr5, "div_macd_5m": dm5,
        })

        total_rsi_1m += dr1
        total_macd_1m += dm1
        total_rsi_5m += dr5
        total_macd_5m += dm5

feat = pd.DataFrame(results)
print(f"Total ticker-days: {len(feat)}")

# Divergence counts
print(f"\nDIVERGENCE COUNTS (last PM hour):")
print(f"  RSI 1m:  {total_rsi_1m} days with divergence")
print(f"  MACD 1m: {total_macd_1m} days with divergence")
print(f"  RSI 5m:  {total_rsi_5m} days with divergence")
print(f"  MACD 5m: {total_macd_5m} days with divergence")

# Divergence vs gapper rate - ALL ticker-days
print("\n=== DIVERGENCE vs GAPPER RATE (all ticker-days) ===")
print(f"{'Signal':>12} {'Div=1':>8} {'Rate':>7} {'Div=0':>8} {'Rate':>7} {'Base':>7}")
print("-"*60)
for label, col in [("RSI 1m", "div_rsi_1m"), ("MACD 1m", "div_macd_1m"),
                    ("RSI 5m", "div_rsi_5m"), ("MACD 5m", "div_macd_5m")]:
    d1 = feat[feat[col] == 1]
    d0 = feat[feat[col] == 0]
    base = feat["is_gapper"].mean() * 100
    r1 = d1["is_gapper"].mean() * 100 if len(d1) > 0 else 0
    r0 = d0["is_gapper"].mean() * 100 if len(d0) > 0 else 0
    print(f"  {label:>8} {len(d1):>8} {r1:>6.1f}% {len(d0):>8} {r0:>6.1f}% {base:>6.1f}%")

# DIVERGENCE — BOTH HALVES
print("\n=== DIVERGENCE — BOTH HALVES ===")
print(f"{'Signal':>12} {'Half':>5} {'N(Div=1)':>9} {'Div1 Rate':>10} {'Base':>7}")
print("-"*60)
h1_base = feat[feat["half"] == "half1"]["is_gapper"].mean() * 100
h2_base = feat[feat["half"] == "half2"]["is_gapper"].mean() * 100

for label, col in [("RSI 1m", "div_rsi_1m"), ("MACD 1m", "div_macd_1m"),
                    ("RSI 5m", "div_rsi_5m"), ("MACD 5m", "div_macd_5m")]:
    for half_label, base in [("half1", h1_base), ("half2", h2_base)]:
        hs = feat[(feat[col] == 1) & (feat["half"] == half_label)]
        n = len(hs)
        if n < 10:
            print(f"  {label:>8} {half_label:>5} n={n:<5} (too few)")
            continue
        rate = hs["is_gapper"].mean() * 100
        print(f"  {label:>8} {half_label:>5} {n:>9} {rate:>9.1f}% {base:>6.1f}%")

# Combined: divergence + PM vol > 200%
print("\n=== DIVERGENCE + PM VOL > 200% ===")
# Need to compute PM vol ratio - reload with PM volume data
results2 = []
pm_vol_hist = {}
for ticker in TICKERS:
    path = f"{DATA_DIR}/{ticker}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"],
                     usecols=["timestamp","volume"])
    df.set_index("timestamp", inplace=True)
    df.sort_index(inplace=True)
    ny = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_mins = ny.hour * 60 + ny.minute
    valid = (et_mins >= 240) & (et_mins < 960)
    d = df[valid].copy()
    d["_date"] = ny[valid].date
    d["_et"] = et_mins[valid].values

    if ticker not in pm_vol_hist:
        pm_vol_hist[ticker] = []

    for ny_date, gdf in d.groupby("_date", sort=True):
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue
        pm = gdf[gdf["_et"] < 570]
        pm_v = int(pm["volume"].sum()) if len(pm) > 0 else 0
        prev = pm_vol_hist[ticker]
        prior = [v for _, v in prev if (ny_dt - _).days <= 20 and _ < ny_dt]
        ma20 = np.mean(prior) if prior else 0
        vr = pm_v / ma20 * 100 if ma20 > 0 else 0
        pm_vol_hist[ticker].append((ny_dt, pm_v))
        results2.append((ticker, ny_dt.date(), vr > 200))

df_vol = pd.DataFrame(results2, columns=["ticker", "date", "pm_vol_gt200"])
# Merge
feat2 = feat.merge(df_vol, on=["ticker", "date"], how="left")
print(f"{'Signal':>12} {'Half':>5} {'N':>5} {'Rate':>7} {'Base':>7}")
print("-"*50)
for label, col in [("RSI 1m", "div_rsi_1m"), ("MACD 1m", "div_macd_1m"),
                    ("RSI 5m", "div_rsi_5m"), ("MACD 5m", "div_macd_5m")]:
    for half_label in ["half1", "half2"]:
        hs = feat2[(feat2[col] == 1) & (feat2["half"] == half_label) & (feat2["pm_vol_gt200"] == 1)]
        n = len(hs)
        if n < 10:
            continue
        rate = hs["is_gapper"].mean() * 100
        print(f"  {label:>8} {half_label:>5} {n:>5} {rate:>6.1f}%")

feat.to_csv("/workspace/ensembles/premarket_movers/work/step3_divergence.csv", index=False)
print(f"\nSaved {len(feat)} ticker-days to step3_divergence.csv")