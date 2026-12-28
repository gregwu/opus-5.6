"""04_measure_htf.py (CLEAN rewrite, turn 36) - Step 4: divergence / oversold on 1h, 4h, daily
bars as of 06:30 PT, plus daily trend and prior days' returns.

Why rewritten: the previous version computed indicators on ALL bars of a NY date (including the
regular session after the open) -> lookahead, and its label window did not match the canonical one.

Rules honored here:
- Canonical label (same as work/step2_clean.py, verified 426/14,645): ticker-day = NY date with bars
  in 04:00-16:00 ET; open = 1m bar at 09:30 ET; first hour = 09:30-10:30 ET; is_gapper =
  (first-hour HIGH - open)/open >= 5%.
- Every feature uses ONLY bars whose desk placement index (backtests/minute_tools.bars: the 1m bar at
  whose close the tf-bar is complete) is <= 06:30 PT of that day.
  - 1h: bars(d, 60); 4h: bars(d, 240); daily: daily(d) (previous day's RTH bar is the last complete).
- Divergence (rustish def, ideas/premarket_div_macd_cross.md): swing low strict 5 bars left,
  1 confirm bar, pairs 5-60 bars apart, price lower low + indicator higher low, known at the
  confirm bar's close. "fresh" = confirm is the LAST complete bar before 06:30 PT;
  "recent" = confirm within the last 5 complete bars.
- Prints summary tables only. No CSV.
"""
import sys
sys.path.insert(0, "/workspace")
import os
import warnings
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")
from backtests.minute_tools import bars, daily

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]
HIGH_VOL = ["AMD","MU","NVDA","MRVL","TSLA","INTC","SNDK","LITE"]

def grp(t):
    if t == "SOXL": return "SOXL"
    if t in HIGH_VOL: return "HighVol"
    return "MegaCap"

def compute_rsi(closes, period=14):
    """Desk RSI (same as work/step3_divergence.py)."""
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
    """Desk MACD histogram, EMA seeded with first value (rustish)."""
    n = len(closes)
    ef = np.empty(n); es = np.empty(n)
    ef[0] = closes[0]; es[0] = closes[0]
    mf = 2.0 / (fast + 1); ms = 2.0 / (slow + 1)
    for i in range(1, n):
        ef[i] = closes[i] * mf + ef[i-1] * (1 - mf)
        es[i] = closes[i] * ms + es[i-1] * (1 - ms)
    macd_line = ef - es
    sig = np.empty(n); sig[0] = macd_line[0]
    m3 = 2.0 / (signal + 1)
    for i in range(1, n):
        sig[i] = macd_line[i] * m3 + sig[i-1] * (1 - m3)
    return macd_line - sig

def compute_ema_last(closes, period):
    e = closes[0]
    m = 2.0 / (period + 1)
    for i in range(1, len(closes)):
        e = closes[i] * m + e * (1 - m)
    return e

def div_confirm_events(closes, ind, left=5, gap_lo=5, gap_hi=60):
    """Bullish divergence confirm-bar indices (rustish def): swing low i (strict 5 left,
    confirm i+1), pair i2-i1 in [5,60], close[i2]<close[i1], ind[i2]>ind[i1]."""
    n = len(closes)
    sw = []
    for i in range(left, n - 1):
        if closes[i] >= closes[i-left:i].max():
            continue
        if closes[i+1] < closes[i]:
            continue
        sw.append(i)
    conf = set()
    m = len(sw)
    for j in range(m):
        i2 = sw[j]
        for k in range(j - 1, -1, -1):
            i1 = sw[k]
            g = i2 - i1
            if g < gap_lo:
                continue
            if g > gap_hi:
                break
            if closes[i2] < closes[i1]:
                v1, v2 = ind[i1], ind[i2]
                if not (np.isnan(v1) or np.isnan(v2)) and v2 > v1:
                    conf.add(i2 + 1)
                    break
    return np.array(sorted(conf), dtype=int)

def rs_bucket(x):
    if np.isnan(x): return "na"
    if x < 30: return "<30"
    if x < 40: return "30-40"
    if x < 60: return "40-60"
    if x < 70: return "60-70"
    return "70+"

results = []
for ticker in TICKERS:
    path = f"{DATA_DIR}/{ticker}_1m.csv"
    if not os.path.exists(path):
        continue
    df = pd.read_csv(path, parse_dates=["timestamp"],
                     usecols=["timestamp","open","high","low","close","volume"])
    df = df.sort_index()
    df.set_index("timestamp", inplace=True)
    ny = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et_m = ny.hour * 60 + ny.minute
    valid = (et_m >= 240) & (et_m < 960)
    d = df[valid].copy()
    d.index = df.index[valid]
    d["_date"] = ny[valid].date
    d["_et"] = et_m[valid].values

    b1 = bars(d, 60)
    b4 = bars(d, 240)
    dd = daily(d)
    if len(b1) < 30 or len(dd) < 30:
        continue

    c1 = b1["close"].values.astype(np.float64)
    c4 = b4["close"].values.astype(np.float64)
    cd = dd["close"].values.astype(np.float64)
    vd = dd["volume"].values.astype(np.float64)

    rsi1 = compute_rsi(c1); macd1 = compute_macd_hist(c1)
    rsi4 = compute_rsi(c4); macd4 = compute_macd_hist(c4)
    rsid = compute_rsi(cd); macdd = compute_macd_hist(cd)

    d1r = div_confirm_events(c1, rsi1);  d1m = div_confirm_events(c1, macd1)
    d4r = div_confirm_events(c4, rsi4);  d4m = div_confirm_events(c4, macd4)
    ddr = div_confirm_events(cd, rsid);  ddm = div_confirm_events(cd, macdd)

    b1i = b1.index.values; b4i = b4.index.values; ddi = dd.index.values

    # canonical labels per NY date (step2_clean)
    opens = d[d["_et"] == 570].groupby("_date")["open"].first()
    fh_high = d[(d["_et"] >= 570) & (d["_et"] < 630)].groupby("_date")["high"].max()

    for ny_date, gdf in d.groupby("_date", sort=True):
        ny_dt = pd.Timestamp(ny_date)
        if ny_dt >= pd.Timestamp("2026-11-01"):
            continue
        if ny_date not in opens.index or ny_date not in fh_high.index:
            continue
        op = float(opens.loc[ny_date]); fh = float(fh_high.loc[ny_date])
        if op <= 0:
            continue
        is_gapper = (fh - op) / op >= 0.05
        half = "half1" if ny_dt < pd.Timestamp("2025-07-01") else "half2"

        # cutoff: 06:30 PT of this date, naive UTC
        cutoff = pd.Timestamp(f"{ny_date} 06:30:00", tz="America/Los_Angeles").tz_convert("UTC").tz_localize(None)
        i1 = int(np.searchsorted(b1i, np.datetime64(cutoff), side="right")) - 1
        i4 = int(np.searchsorted(b4i, np.datetime64(cutoff), side="right")) - 1
        idd = int(np.searchsorted(ddi, np.datetime64(cutoff), side="right")) - 1

        r1 = rsi1[i1] if i1 >= 15 else np.nan
        r4 = rsi4[i4] if i4 >= 15 else np.nan
        rd = rsid[idd] if idd >= 15 else np.nan

        def divflag(events, last_idx, window):
            if len(events) == 0 or last_idx < 0:
                return 0
            pos = int(np.searchsorted(events, last_idx - window + 1, side="left"))
            return 1 if pos < len(events) and events[pos] <= last_idx else 0

        fresh_r1 = 1 if (len(d1r) and d1r[-1] == i1) else 0
        fresh_m1 = 1 if (len(d1m) and d1m[-1] == i1) else 0
        fresh_r4 = 1 if (len(d4r) and d4r[-1] == i4) else 0
        fresh_m4 = 1 if (len(d4m) and d4m[-1] == i4) else 0
        fresh_rd = 1 if (len(ddr) and ddr[-1] == idd) else 0
        fresh_md = 1 if (len(ddm) and ddm[-1] == idd) else 0
        rec_r1 = divflag(d1r, i1, 5); rec_m1 = divflag(d1m, i1, 5)
        rec_r4 = divflag(d4r, i4, 5); rec_m4 = divflag(d4m, i4, 5)
        rec_rd = divflag(ddr, idd, 5); rec_md = divflag(ddm, idd, 5)

        # daily trend / prior returns (all from bars placed <= cutoff, i.e. through yesterday)
        prev_ret = ret3d = ret5d = np.nan
        streak = 0
        rvol = de_daily = np.nan
        if idd >= 1:
            pc = cd[idd - 1]
            if pc > 0:
                prev_ret = (cd[idd] - pc) / pc * 100
            s = 1
            for pp in range(idd - 1, max(0, idd - 21), -1):
                if pp < 1: break
                r = (cd[pp] - cd[pp-1]) / cd[pp-1]
                if np.sign(r) == np.sign(prev_ret) and r != 0:
                    s += 1
                else:
                    break
            streak = s
            if idd >= 3 and cd[idd-3] > 0: ret3d = (cd[idd] - cd[idd-3]) / cd[idd-3] * 100
            if idd >= 5 and cd[idd-5] > 0: ret5d = (cd[idd] - cd[idd-5]) / cd[idd-5] * 100
            if idd >= 21:
                mv = vd[idd-20:idd].mean()
                if mv > 0: rvol = vd[idd-1] / mv
        if idd + 1 >= 50:
            e50 = compute_ema_last(cd[:idd+1], 50)
            if e50 > 0: de_daily = (cd[idd] / e50 - 1) * 100

        results.append({
            "ticker": ticker, "group": grp(ticker), "half": half, "is_gapper": is_gapper,
            "rsi_1h": r1, "rsi_4h": r4, "rsi_daily": rd,
            "fresh_r1": fresh_r1, "fresh_m1": fresh_m1, "fresh_r4": fresh_r4,
            "fresh_m4": fresh_m4, "fresh_rd": fresh_rd, "fresh_md": fresh_md,
            "rec_r1": rec_r1, "rec_m1": rec_m1, "rec_r4": rec_r4,
            "rec_m4": rec_m4, "rec_rd": rec_rd, "rec_md": rec_md,
            "prev_ret": prev_ret, "ret3d": ret3d, "ret5d": ret5d,
            "streak": streak, "rvol": rvol, "de_daily": de_daily,
        })

out = pd.DataFrame(results)
print(f"rows={len(out)}  gappers={int(out.is_gapper.sum())} ({out.is_gapper.mean()*100:.2f}%)")
for hl in ["half1", "half2"]:
    s = out[out.half == hl]
    print(f"  {hl}: n={len(s)} gappers={int(s.is_gapper.sum())} base={s.is_gapper.mean()*100:.2f}%")
print("by group:", {g: f"{len(s)}/{int(s.is_gapper.sum())}={s.is_gapper.mean()*100:.1f}%"
                    for g, s in out.groupby("group")})

h1 = out[out.half == "half1"]; h2 = out[out.half == "half2"]
b1r, b2r = h1.is_gapper.mean()*100, h2.is_gapper.mean()*100

def rate_line(label, mask, note=""):
    s1, s2 = h1[mask[h1.index]], h2[mask[h2.index]]
    def f(s, base):
        n = len(s)
        if n == 0: return "n=0"
        return f"n={n} {s.is_gapper.mean()*100:.1f}% (base {base:.1f}%)"
    print(f"  {label:<34} H1 {f(s1,b1r):<28} H2 {f(s2,b2r):<28} {note}")

print("\n=== DIVERGENCE (fresh = confirm on last complete bar; recent = confirm within last 5) ===")
for lab, col in [("RSI 1h fresh","fresh_r1"),("MACD 1h fresh","fresh_m1"),
                 ("RSI 4h fresh","fresh_r4"),("MACD 4h fresh","fresh_m4"),
                 ("RSI daily fresh","fresh_rd"),("MACD daily fresh","fresh_md"),
                 ("RSI 1h recent","rec_r1"),("MACD 1h recent","rec_m1"),
                 ("RSI 4h recent","rec_r4"),("MACD 4h recent","rec_m4"),
                 ("RSI daily recent","rec_rd"),("MACD daily recent","rec_md")]:
    rate_line(lab, out[col] == 1)

print("\n=== RSI LEVEL buckets (last complete bar before 06:30 PT) ===")
for tfname, col in [("1h","rsi_1h"),("4h","rsi_4h"),("daily","rsi_daily")]:
    b = out[col].map(rs_bucket)
    for bk in ["<30","30-40","40-60","60-70","70+"]:
        rate_line(f"RSI {tfname} {bk}", b == bk)

print("\n=== YESTERDAY'S RETURN buckets ===")
for lo, hi, lab in [(-100,-5,"<-5%"),(-5,-2,"-5 to -2%"),(-2,0,"-2 to 0%"),
                    (0,2,"0-2%"),(2,5,"2-5%"),(5,100,">5%")]:
    rate_line(f"prev_ret {lab}", (out.prev_ret >= lo) & (out.prev_ret < hi))

print("\n=== 5-DAY RETURN buckets ===")
for lo, hi, lab in [(-100,-5,"<-5%"),(-5,-2,"-5 to -2%"),(-2,2,"-2 to 2%"),
                    (2,5,"2-5%"),(5,100,">5%")]:
    rate_line(f"ret5d {lab}", (out.ret5d >= lo) & (out.ret5d < hi))

print("\n=== STREAK (consecutive same-sign daily returns through yesterday) ===")
for s in [2,3,4,5]:
    rate_line(f"streak>={s}", out.streak >= s)

print("\n=== YESTERDAY'S RVOL (volume / mean of 20 sessions before) ===")
for lo, hi, lab in [(0,0.8,"<0.8x"),(0.8,1.0,"0.8-1.0x"),(1.0,1.5,"1.0-1.5x"),
                    (1.5,2.0,"1.5-2.0x"),(2.0,100,">2x")]:
    rate_line(f"rvol {lab}", (out.rvol >= lo) & (out.rvol < hi))

print("\n=== DAILY EMA(50) DISTANCE ===")
for lo, hi, lab in [(-100,-10,"<-10%"),(-10,-3,"-10 to -3%"),(-3,0,"-3 to 0%"),
                    (0,3,"0-3%"),(3,100,">3%")]:
    rate_line(f"de_daily {lab}", (out.de_daily >= lo) & (out.de_daily < hi))

print("\n=== ONE COMBO (pre-registered, not a sweep): daily RSI<40 & RSI-1h divergence recent ===")
rate_line("rsi_daily<40 & rec_r1", (out.rsi_daily < 40) & (out.rec_r1 == 1))