"""04_measure_htf.py - Step 4: HTF divergence and oversold on 1h, 4h, daily as of 06:30 PT.
Efficient bulk version.
"""
import sys, time
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")
from backtests.minute_tools import bars, daily, pt_minutes, et_minutes, pt_date

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]: return "HighVol"
    return "MegaCap"

def compute_rsi(closes, period=14):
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

def compute_macd_hist(closes, fast=12, slow=26, signal=9):
    ef = np.full(len(closes), np.nan)
    es = np.full(len(closes), np.nan)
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
    signal_line = np.full(len(closes), np.nan)
    if np.isnan(macd_line).sum() == 0:
        first_valid = np.argwhere(~np.isnan(macd_line))[0, 0] if np.any(~np.isnan(macd_line)) else 0
        signal_line[first_valid] = macd_line[first_valid]
        mult3 = 2.0 / (signal + 1)
        for i in range(first_valid + 1, len(closes)):
            if np.isnan(macd_line[i]):
                signal_line[i] = np.nan
            else:
                signal_line[i] = macd_line[i] * mult3 + signal_line[i-1] * (1 - mult3)
    hist = np.where(~np.isnan(macd_line) & ~np.isnan(signal_line),
                    macd_line - signal_line, np.nan)
    return hist

def find_divergence_1d(closes, indicator, last_idx=None):
    """Bullish divergence where the confirm bar is at last_idx (or the very last bar).
    Swing low: 5-bar strict left, confirm at i+1. Gap 5-60 bars. Price lower, indicator higher.
    """
    n = len(closes)
    if n < 12:
        return 0

    if last_idx is None:
        last_idx = n - 1

    # Find ALL swing lows
    swings = []
    for i in range(5, n - 1):
        if closes[i] >= closes[i - 5:i].max():
            continue
        if closes[i + 1] < closes[i]:
            continue
        swings.append(i)

    if not swings:
        return 0

    # Check if any swing has confirm at last_idx
    confirm_at_last = (swings[-1] + 1) == last_idx if swings else False

    for j in range(len(swings)):
        i2 = swings[j]
        # Second swing's confirm must be the last bar
        if i2 + 1 != last_idx:
            continue
        # Gap constraint
        if i2 < last_idx - 60:
            continue
        if i2 < last_idx - 40:
            continue  # tighter bound

        for k in range(j - 1, -1, -1):
            i1 = swings[k]
            gap = i2 - i1
            if gap < 5 or gap > 60:
                continue
            if gap > 40:
                break

            if closes[i2] >= closes[i1]:
                continue

            v1 = indicator[i1]
            v2 = indicator[i2]
            if np.isnan(v1) or np.isnan(v2):
                continue
            if v2 > v1:
                return 1

    return 0

def compute_ema_val(closes, period):
    if len(closes) == 0:
        return np.nan
    ema = closes[0]
    mult = 2.0 / (period + 1)
    for i in range(1, len(closes)):
        ema = closes[i] * mult + ema * (1 - mult)
    return ema

start = time.time()
results = []

for ticker in TICKERS:
    t0 = time.time()
    d = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    if len(d) < 100:
        continue

    # --- Compute 1h bars ---
    d_1h = bars(d, 60)
    d_1h["pt_m"] = pt_minutes(d_1h.index)
    ny_1h = pd.DatetimeIndex(d_1h.index).tz_localize("UTC").tz_convert("America/New_York").date
    d_1h["_ny"] = ny_1h
    d_1h["_ptd"] = pt_date(d_1h.index)  # pt date for 1m-level reference

    # --- Compute 4h bars ---
    d_4h = bars(d, 240)
    d_4h["pt_m"] = pt_minutes(d_4h.index)
    d_4h["_ny"] = pd.DatetimeIndex(d_4h.index).tz_localize("UTC").tz_convert("America/New_York").date

    # --- Daily bars (RTH) ---
    d_daily = daily(d)
    d_daily["_ny"] = pd.DatetimeIndex(d_daily.index).tz_localize("UTC").tz_convert("America/New_York").date

    # --- All unique NY trading dates before exam ---
    all_ny = sorted(set(d_daily["_ny"]))
    all_ny = [x for x in all_ny if pd.Timestamp(x).date() < pd.Timestamp("2026-11-01").date()]
    if not all_ny:
        continue

    all_ny_ts = [pd.Timestamp(x) for x in all_ny]

    # --- Get the index where we have RTH open bars for each NY date ---
    et_1m = et_minutes(d.index)
    rth_mask = (et_1m == 570)
    rth_days = pd.DataFrame({"open": d["open"].loc[rth_mask], "date": np.asarray(pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York").date)[rth_mask]})
    rth_dict = dict(zip(rth_days["date"], rth_days["open"]))

    # --- 1h: pre-compute indicators on the full 1h series, then assign to days ---
    # For divergence, we need ALL 1h bars per day (not just PM bars)
    # because divergence can be on any bar
    # Group 1h bars by NY date
    g1h_all = d_1h.groupby("_ny")
    g1h_pm = d_1h[d_1h["pt_m"] <= 390].groupby("_ny")

    # Pre-compute indicators for each day's 1h bars
    h1_div_rsi = {}; h1_div_macd = {}; h1_rsi = {}; h1_bb = {}; h1_de = {}
    for ny_d, grp_d in g1h_all:
        cl = grp_d["close"].values.astype(np.float64)
        if len(cl) < 20:
            continue
        rsi = compute_rsi(cl, 14)
        macd_h = compute_macd_hist(cl, 12, 26, 9)
        li = len(cl) - 1

        # Divergence: second swing confirm at last_idx
        dr = find_divergence_1d(cl, rsi, last_idx=li)
        dm = find_divergence_1d(cl, macd_h, last_idx=li)
        h1_div_rsi[ny_d] = dr
        h1_div_macd[ny_d] = dm

        # RSI at last bar (only if last bar is PM bar)
        if ny_d in g1h_pm.groups and len(g1h_pm.get_group(ny_d)) > 0:
            h1_rsi[ny_d] = rsi[li]
            # BB
            sma = np.mean(cl[-20:])
            std = np.std(cl[-20:], ddof=1)
            if std > 0:
                h1_bb[ny_d] = (cl[li] - (sma - 2*std)) / (2*std*2)
            # EMA(50)
            if len(cl) >= 50:
                ema50 = compute_ema_val(cl, 50)
                if ema50 > 0:
                    h1_de[ny_d] = (cl[li] / ema50 - 1) * 100

    # --- 4h: same ---
    g4h_all = d_4h.groupby("_ny")
    g4h_pm = d_4h[d_4h["pt_m"] <= 390].groupby("_ny")
    h4_div_rsi = {}; h4_div_macd = {}; h4_rsi = {}; h4_bb = {}
    for ny_d, grp_d in g4h_all:
        cl = grp_d["close"].values.astype(np.float64)
        if len(cl) < 20:
            continue
        rsi = compute_rsi(cl, 14)
        macd_h = compute_macd_hist(cl, 12, 26, 9)
        li = len(cl) - 1
        dr = find_divergence_1d(cl, rsi, last_idx=li)
        dm = find_divergence_1d(cl, macd_h, last_idx=li)
        h4_div_rsi[ny_d] = dr
        h4_div_macd[ny_d] = dm
        if ny_d in g4h_pm.groups and len(g4h_pm.get_group(ny_d)) > 0:
            h4_rsi[ny_d] = rsi[li]
            sma = np.mean(cl[-20:])
            std = np.std(cl[-20:], ddof=1)
            if std > 0:
                h4_bb[ny_d] = (cl[li] - (sma - 2*std)) / (2*std*2)

    # --- Daily: RSI, returns, trend ---
    d_sorted = d_daily.sort_index()
    if len(d_sorted) >= 15:
        cl_d = d_sorted["close"].values.astype(np.float64)
        vol_d = d_sorted["volume"].values.astype(np.float64)
        rsi_d = compute_rsi(cl_d, 14)
        ema50_d = compute_ema_val(cl_d, 50)

        # Prior daily returns and RVOL for each bar
        day_data = list(zip(d_sorted["_ny"], cl_d, vol_d, rsi_d))
        for idx, (ny_d, close_p, vol_p, rsi_v) in enumerate(day_data):
            if pd.Timestamp(ny_d).date() >= pd.Timestamp("2026-11-01").date():
                break

            under30 = 1 if rsi_v < 30 else 0
            if rsi_v < 20: bucket = "<20"
            elif rsi_v < 30: bucket = "20-30"
            elif rsi_v < 40: bucket = "30-40"
            elif rsi_v < 50: bucket = "40-50"
            elif rsi_v < 60: bucket = "50-60"
            elif rsi_v < 70: bucket = "60-70"
            else: bucket = "70+"

            # Daily divergence: check last 30 daily bars for price lower low + RSI higher low
            dv = 0
            if len(cl_d) >= 3:
                look = min(30, idx + 1)
                cl_look = cl_d[idx - look + 1:idx + 1]
                rsi_look = rsi_d[idx - look + 1:idx + 1]
                swings_d = []
                for si in range(1, len(cl_look) - 1):
                    if cl_look[si] < cl_look[si-1] and cl_look[si] < cl_look[si+1]:
                        swings_d.append(si)
                if len(swings_d) >= 2:
                    for si_idx in range(len(swings_d) - 1, 0, -1):
                        i2 = swings_d[si_idx]
                        for sj_idx in range(si_idx - 1, -1, -1):
                            i1 = swings_d[sj_idx]
                            if 2 <= i2 - i1 <= 20:
                                if cl_look[i2] < cl_look[i1] and rsi_look[i2] > rsi_look[i1]:
                                    dv = 1
                                    break
                        if dv:
                            break

            # Prior days' returns
            prev_ret = np.nan  # yesterday's return
            ret3d = np.nan     # 3-day return
            ret5d = np.nan     # 5-day return
            streak = 0         # consecutive up/down days
            rvol = np.nan      # yesterday's RVOL

            if idx >= 1:
                prev_close_d = cl_d[idx - 1]
                if prev_close_d > 0:
                    prev_ret = (close_p - prev_close_d) / prev_close_d
                    # Consecutive days up/down from yesterday backwards
                    s = 1
                    for pp in range(idx - 1, max(0, idx - 21), -1):
                        r = (cl_d[pp] - cl_d[pp-1]) / cl_d[pp-1] if pp > 0 and cl_d[pp-1] > 0 else 0
                        if (r > 0) == (prev_ret > 0):
                            s += 1
                        else:
                            break
                    streak = s

            if idx >= 3:
                close_3d = cl_d[idx - 3]
                if close_3d > 0:
                    ret3d = (close_p - close_3d) / close_3d

            if idx >= 5:
                close_5d = cl_d[idx - 5]
                if close_5d > 0:
                    ret5d = (close_p - close_5d) / close_5d

            # RVOL: yesterday's volume / mean of prior 20 days
            if idx >= 2:
                prev_vol = vol_d[idx - 1]
                prior_vols = []
                for pp in range(idx - 2, max(0, idx - 22), -1):
                    prior_vols.append(vol_d[pp])
                if len(prior_vols) >= 3:
                    mean_vol = np.mean(prior_vols)
                    if mean_vol > 0:
                        rvol = prev_vol / mean_vol

            # EMA(50) distance on daily
            de_daily = np.nan
            if len(cl_d) >= 50 and ema50_d > 0:
                de_daily = (close_p / ema50_d - 1) * 100

            g1h_d = g1h_all.get_group(ny_d) if ny_d in g1h_all.groups else None
            r1h = h1_rsi.get(ny_d, np.nan)
            bb1 = h1_bb.get(ny_d, np.nan)
            de1 = h1_de.get(ny_d, np.nan)
            d1h_div = h1_div_rsi.get(ny_d, 0)
            d1m_div = h1_div_macd.get(ny_d, 0)
            d4h_div = h4_div_rsi.get(ny_d, 0)
            d4m_div = h4_div_macd.get(ny_d, 0)

            open_p = rth_dict.get(ny_d, np.nan)
            if not np.isnan(open_p) and open_p > 0 and g1h_d is not None:
                fh = g1h_d[(g1h_d["pt_m"] >= 390) & (g1h_d["pt_m"] < 450)]
                fh_high = fh["high"].max() if len(fh) > 0 else open_p
                is_gapper = (fh_high - open_p) / open_p >= 0.05
            else:
                is_gapper = False

            half = "half1" if pd.Timestamp(ny_d) < pd.Timestamp("2025-07-01") else "half2"

            results.append({
                "ticker": ticker, "date": ny_d, "group": grp(ticker), "half": half,
                "is_gapper": is_gapper,
                "div_rsi_1h": d1h_div, "div_macd_1h": d1m_div,
                "div_rsi_4h": d4h_div, "div_macd_4h": d4m_div,
                "div_rsi_daily": dv,
                "rsi_daily": round(rsi_v, 1) if not np.isnan(rsi_v) else np.nan,
                "rsi_1h": round(r1h, 1) if not np.isnan(r1h) else np.nan,
                "bb_1h": round(bb1, 3) if not np.isnan(bb1) else np.nan,
                "de_1h": round(de1, 2) if not np.isnan(de1) else np.nan,
                "daily_rsi_under30": under30,
                "daily_rsi_bucket": bucket,
                "prev_ret": round(prev_ret * 100, 2) if not np.isnan(prev_ret) else np.nan,
                "ret3d": round(ret3d * 100, 2) if not np.isnan(ret3d) else np.nan,
                "ret5d": round(ret5d * 100, 2) if not np.isnan(ret5d) else np.nan,
                "streak": streak,
                "rvol": round(rvol, 2) if not np.isnan(rvol) else np.nan,
                "de_daily": round(de_daily, 2) if not np.isnan(de_daily) else np.nan,
            })

    print(f"{ticker}: {time.time()-t0:.1f}s, {len(results)} rows", flush=True)

out = pd.DataFrame(results)

print(f"\nTotal: {len(out)} rows")
print(f"By group:\n{out.groupby('group').size()}")
print(f"By half:\n{out.groupby('half').size()}")

base = out["is_gapper"].mean() * 100
h1 = out[out["half"] == "half1"]
h2 = out[out["half"] == "half2"]
print(f"\nBase: {base:.1f}%  H1: {h1['is_gapper'].mean()*100:.1f}%  H2: {h2['is_gapper'].mean()*100:.1f}%")

print("\n=== DIVERGENCE RATES ===")
for label, col in [("RSI 1h", "div_rsi_1h"), ("MACD 1h", "div_macd_1h"),
                    ("RSI 4h", "div_rsi_4h"), ("MACD 4h", "div_macd_4h"),
                    ("RSI daily", "div_rsi_daily")]:
    d1 = out[out[col] == 1]
    d0 = out[out[col] == 0]
    print(f"  {label:>10}: Div1={len(d1):>5} rate={d1['is_gapper'].mean()*100:.1f}%  Div0={len(d0):>5} rate={d0['is_gapper'].mean()*100:.1f}%")

print("\n=== BOTH HALVES ===")
for label, col in [("RSI 1h", "div_rsi_1h"), ("MACD 1h", "div_macd_1h"),
                    ("RSI 4h", "div_rsi_4h"), ("MACD 4h", "div_macd_4h"),
                    ("RSI daily", "div_rsi_daily")]:
    for hl in ["half1", "half2"]:
        hs = out[(out[col] == 1) & (out["half"] == hl)]
        b = h1["is_gapper"].mean()*100 if hl == "half1" else h2["is_gapper"].mean()*100
        print(f"  {label:>10} {hl}: n={len(hs):>5} rate={hs['is_gapper'].mean()*100:.1f}% base={b:.1f}%")

print("\n=== DAILY RSI BUCKETS ===")
for b in sorted(out["daily_rsi_bucket"].unique()):
    if b == "na": continue
    sub = out[out["daily_rsi_bucket"] == b]
    if len(sub) < 30: print(f"  {b}: n={len(sub)} skip")
    else: print(f"  {b}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

print("\n=== DAILY RSI UNDER 30 ===")
u30 = out[out["daily_rsi_under30"] == 1]
n30 = out[out["daily_rsi_under30"] == 0]
print(f"  under30: {len(u30)} rate={u30['is_gapper'].mean()*100:.1f}%")
print(f"  >=30: {len(n30)} rate={n30['is_gapper'].mean()*100:.1f}%")

print("\n=== BB_1H BUCKETS ===")
for lo, hi, lab in [(-5, 0, "<0"), (0, 0.2, "0-0.2"), (0.2, 0.5, "0.2-0.5"),
                     (0.5, 0.8, "0.5-0.8"), (0.8, 1.0, "0.8-1.0"), (1.0, 10, ">1.0")]:
    sub = out[(out["bb_1h"] >= lo) & (out["bb_1h"] < hi)]
    if len(sub) < 30: print(f"  {lab}: n={len(sub)} skip")
    else: print(f"  {lab}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

print("\n=== COMBO: RSI 1h div & BB_1H < 0 ===")
c = out[(out["div_rsi_1h"] == 1) & (out["bb_1h"] < 0)]
print(f"  total: n={len(c)} rate={c['is_gapper'].mean()*100:.1f}%")
c1 = c[c["half"]=="half1"]; c2 = c[c["half"]=="half2"]
print(f"  H1: n={len(c1)} rate={c1['is_gapper'].mean()*100:.1f}%")
print(f"  H2: n={len(c2)} rate={c2['is_gapper'].mean()*100:.1f}%")

print("\n=== COMBO: MACD 1h div & BB_1H < 0 ===")
c = out[(out["div_macd_1h"] == 1) & (out["bb_1h"] < 0)]
print(f"  total: n={len(c)} rate={c['is_gapper'].mean()*100:.1f}%")

print("\n=== COMBO: Daily RSI < 30 & RSI 1h div ===")
c = out[(out["daily_rsi_under30"] == 1) & (out["div_rsi_1h"] == 1)]
print(f"  total: n={len(c)} rate={c['is_gapper'].mean()*100:.1f}%")
c1 = c[c["half"]=="half1"]; c2 = c[c["half"]=="half2"]
if len(c1)>0: print(f"  H1: n={len(c1)} rate={c1['is_gapper'].mean()*100:.1f}%")
if len(c2)>0: print(f"  H2: n={len(c2)} rate={c2['is_gapper'].mean()*100:.1f}%")

# By group
print("\n=== BY GROUP: Divergence ===")
for g in ["SOXL", "HighVol", "MegaCap"]:
    sub = out[out["group"] == g]
    print(f"\n{g}: n={len(sub)} base={sub['is_gapper'].mean()*100:.1f}%")
    for label, col in [("RSI 1h", "div_rsi_1h"), ("MACD 1h", "div_macd_1h"),
                        ("RSI 4h", "div_rsi_4h"), ("MACD 4h", "div_macd_4h"),
                        ("RSI daily", "div_rsi_daily")]:
        d1 = sub[sub[col] == 1]
        if len(d1) > 0:
            print(f"  {label}: {len(d1)} rate={d1['is_gapper'].mean()*100:.1f}%")

# === Prior daily returns ===
print("\n=== YESTERDAY'S RETURN BUCKETS ===")
prev_ok = out["prev_ret"].dropna()
for lo, hi, lab in [(-10, -5, "-10 to -5%"), (-5, -2, "-5 to -2%"), (-2, 0, "-2 to 0%"),
                     (0, 2, "0-2%"), (2, 5, "2-5%"), (5, 20, ">5%")]:
    sub = out[(out["prev_ret"] >= lo) & (out["prev_ret"] < hi)]
    if len(sub) < 30: print(f"  {lab}: n={len(sub)} skip")
    else: print(f"  {lab}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

# === 3-day returns ===
print("\n=== 3-DAY RETURN BUCKETS ===")
for lo, hi, lab in [(-10, -3, "-10 to -3%"), (-3, 0, "-3 to 0%"),
                     (0, 3, "0-3%"), (3, 10, "3-10%")]:
    sub = out[(out["ret3d"] >= lo) & (out["ret3d"] < hi)]
    if len(sub) < 30: print(f"  {lab}: n={len(sub)} skip")
    else: print(f"  {lab}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

# === Streak ===
print("\n=== CONSECUTIVE DAY STREAK ===")
for s in range(1, 6):
    sub = out[out["streak"] >= s]
    if len(sub) < 30: print(f"  streak>={s}: n={len(sub)} skip")
    else: print(f"  streak>={s}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

# === RVOL ===
print("\n=== YESTERDAY'S RVOL ===")
for lo, hi, lab in [(0, 0.8, "<0.8x"), (0.8, 1.0, "0.8-1.0x"), (1.0, 1.5, "1.0-1.5x"),
                     (1.5, 2.0, "1.5-2.0x"), (2.0, 5.0, "2.0-5.0x"), (5.0, 100, ">5x")]:
    sub = out[(out["rvol"] >= lo) & (out["rvol"] < hi)]
    if len(sub) < 30: print(f"  {lab}: n={len(sub)} skip")
    else: print(f"  {lab}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

# === EMA daily distance ===
print("\n=== DAILY EMA(50) DISTANCE ===")
for lo, hi, lab in [(-10, -3, "<-3%"), (-3, -1, "-3 to -1%"), (-1, 0, "-1 to 0%"),
                     (0, 3, "0-3%"), (3, 10, "3-10%"), (10, 100, ">10%")]:
    sub = out[(out["de_daily"] >= lo) & (out["de_daily"] < hi)]
    if len(sub) < 30: print(f"  {lab}: n={len(sub)} skip")
    else: print(f"  {lab}: {sub['is_gapper'].sum()}/{len(sub)} = {sub['is_gapper'].mean()*100:.1f}%")

# === COMBOS: Prior returns + daily RSI bucket ===
print("\n=== COMBO: prior_ret -2 to 0% & daily_rsi 30-40 ===")
c = out[(out["prev_ret"] >= -2) & (out["prev_ret"] < 0) & (out["daily_rsi_bucket"] == "30-40")]
print(f"  total: n={len(c)} rate={c['is_gapper'].mean()*100:.1f}%")
c1 = c[c["half"]=="half1"]; c2 = c[c["half"]=="half2"]
print(f"  H1: n={len(c1)} rate={c1['is_gapper'].mean()*100:.1f}% base={h1['is_gapper'].mean()*100:.1f}%")
print(f"  H2: n={len(c2)} rate={c2['is_gapper'].mean()*100:.1f}% base={h2['is_gapper'].mean()*100:.1f}%")

print("\n=== COMBO: prior_ret > 2% & daily_rsi 60-70 ===")
c = out[(out["prev_ret"] > 2) & (out["daily_rsi_bucket"] == "60-70")]
print(f"  total: n={len(c)} rate={c['is_gapper'].mean()*100:.1f}%")

print("\n=== COMBO: streak >= 3 & daily_rsi < 30 ===")
c = out[(out["streak"] >= 3) & (out["daily_rsi_under30"] == 1)]
print(f"  total: n={len(c)} rate={c['is_gapper'].mean()*100:.1f}%")
c1 = c[c["half"]=="half1"]; c2 = c[c["half"]=="half2"]
print(f"  H1: n={len(c1)} rate={c1['is_gapper'].mean()*100:.1f}%")
print(f"  H2: n={len(c2)} rate={c2['is_gapper'].mean()*100:.1f}%")

out.to_csv("/workspace/ensembles/premarket_movers/work/htf_features_v2.csv", index=False)
print(f"\nSaved {len(out)} rows. Total: {time.time()-start:.1f}s")