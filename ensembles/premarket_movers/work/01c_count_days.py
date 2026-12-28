"""01c_count_days.py - Step 1 (turn 72): canonical labels + gap vs prior close, both halves.

Label construction = verify_counts.py exactly (ET minutes of bar START; open = bar whose START is
09:30 ET (et==570); first-hour high = max high of bars et 570..629; gapper if high/open-1 >= 5%).
Gap = (09:30 ET open / prior close - 1)*100, prior close = close of the 15:59 ET bar (et==959) of
the previous session that has one (greg's fixed definition from the SOXX section).
Run: python3 ensembles/premarket_movers/work/01c_count_days.py
"""
import sys
sys.path.insert(0, "/workspace")
import os
import pandas as pd
import numpy as np

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = sorted(f[:-7] for f in os.listdir(DATA_DIR) if f.endswith("_1m.csv"))

rows = []  # (ticker, date, half, gapper, gap_pct)

for ticker in TICKERS:
    df = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    ny = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et = np.asarray(ny.hour * 60 + ny.minute)
    df["_day"] = ny.date
    df["_et"] = et

    # prior-session 15:59 ET close map: ny_date -> close of et==959 bar
    prev_close = {}
    last_close = None
    for ny_date, gd in df.groupby("_day"):
        m = gd["_et"] == 959
        if m.any():
            c = gd["close"].values[m][0]
            if last_close is not None:
                prev_close[ny_date] = last_close
            last_close = c
    # note: prev_close[d] = close of the most recent earlier session that had a 15:59 bar

    for ny_date, gd in df.groupby("_day"):
        open_m = gd["_et"] == 570
        fh_m = (gd["_et"] >= 570) & (gd["_et"] < 630)
        if not open_m.any() or not fh_m.any():
            continue
        open_price = gd["open"].values[open_m][0]
        if not np.isfinite(open_price) or open_price <= 0:
            continue
        fh_high = gd["high"].values[fh_m].max()
        gapper = (fh_high / open_price - 1) * 100 >= 5.0
        pc = prev_close.get(ny_date)
        gap = (open_price / pc - 1) * 100 if pc and np.isfinite(pc) and pc > 0 else np.nan
        half = "H1" if ny_date < pd.Timestamp("2025-07-01").date() else "H2"
        rows.append((ticker, ny_date, half, gapper, gap))
    del df

res = pd.DataFrame(rows, columns=["ticker", "date", "half", "gapper", "gap"])
print(f"rows={len(res)}  gappers={int(res['gapper'].sum())}  (human: 14,428 days, 426 gappers)")
print(res.groupby("half")["gapper"].agg(["count", "sum", "mean"]))
print("gap NaN (no prior 15:59 bar):", int(res["gap"].isna().sum()))

edges = [-np.inf, -3, -2, -1, -0.5, 0, 0.5, 1, 2, 3, np.inf]
labels = ["<-3", "-3..-2", "-2..-1", "-1..-0.5", "-0.5..0", "0..0.5", "0.5..1", "1..2", "2..3", ">=3"]
res["bucket"] = pd.cut(res["gap"], bins=edges, labels=labels)
tbl = res.groupby(["half", "bucket"], observed=True)["gapper"].agg(["count", "sum", "mean"])
tbl["mean"] = (tbl["mean"] * 100).round(2)
tbl.columns = ["n", "gappers", "rate%"]
print(tbl.to_string())

print("\nper-ticker gapper rate for gap >= +2% vs rest (both halves):")
res["big_up"] = res["gap"] >= 2
t = res[res["gap"].notna()].groupby(["ticker", "big_up"])["gapper"].agg(["count", "sum", "mean"])
t["mean"] = (t["mean"] * 100).round(2)
t.columns = ["n", "gappers", "rate%"]
print(t.to_string())