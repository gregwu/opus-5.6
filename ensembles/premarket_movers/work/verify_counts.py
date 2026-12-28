"""verify_counts.py - canonical gapper-count verification + zero-volume data-quality check.

Rewritten turn 55: the old per-day lambda loop broke on this pandas version.
Label construction follows the turn-47 lesson: canonical label uses ET minutes of
bar START (no +1); open = the bar whose START is 09:30 ET (et == 570).
Also folds in the zero-volume check that lived in the rejected work/17_zero_vol_bars.py
(work/ is full at 20 scripts; monitor #411 asked for this to be rerunnable).
"""
import sys
sys.path.insert(0, "/workspace")
import pandas as pd
import numpy as np
import os

DATA_DIR = "/workspace/data/minute_sip"
TICKERS = sorted(f[:-7] for f in os.listdir(DATA_DIR) if f.endswith("_1m.csv"))

rows = []
pm_bars = rth_bars = pm_zero = rth_zero = fh_zero = pm_nan = 0

for ticker in TICKERS:
    df = pd.read_csv(f"{DATA_DIR}/{ticker}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    ny = pd.DatetimeIndex(df.index).tz_localize("UTC").tz_convert("America/New_York")
    et = np.asarray(ny.hour * 60 + ny.minute)
    day = pd.Series(ny.date, index=df.index)

    # zero-volume / NaN check over whole file
    pm = (et >= 240) & (et < 570)
    rth = (et >= 570) & (et < 960)
    fh = (et >= 570) & (et < 630)
    pm_bars += int(pm.sum()); rth_bars += int(rth.sum())
    pm_zero += int((df["volume"][pm] == 0).sum())
    rth_zero += int((df["volume"][rth] == 0).sum())
    fh_zero += int((df["volume"][fh] == 0).sum())
    pm_nan += int(df[["open", "high", "low", "close"]][pm].isna().any(axis=1).sum())

    # canonical labels, per NY date
    df["_day"] = day.values
    g = df.groupby("_day")
    for ny_date, gd in g:
        ny_gd = pd.DatetimeIndex(gd.index).tz_localize("UTC").tz_convert("America/New_York")
        etd = np.asarray(ny_gd.hour * 60 + ny_gd.minute)
        open_m = etd == 570
        fh_m = (etd >= 570) & (etd < 630)
        if not open_m.any() or not fh_m.any():
            continue
        open_price = gd["open"].values[open_m][0]
        if not np.isfinite(open_price) or open_price <= 0:
            continue
        fh_high = gd["high"].values[fh_m].max()
        rows.append((ticker, ny_date, (fh_high / open_price - 1) * 100 >= 5.0))
    del df

res = pd.DataFrame(rows, columns=["ticker", "date", "gapper"])
res["half"] = np.where(pd.to_datetime(res["date"]) < pd.Timestamp("2025-07-01"), "H1", "H2")
print(f"rows={len(res)}  gappers={int(res['gapper'].sum())}  (human: 14,428 days, 426 gappers)")
print(res.groupby("ticker")["gapper"].agg(["count", "sum"]).sort_values("sum", ascending=False).head(12))
print(res.groupby("half")["gapper"].agg(["count", "sum"]))

print("\nZero-volume / NaN check (whole files, all 20 tickers):")
print(f"pre-market bars (04:00-09:30 ET): {pm_bars:,}  zero-volume {pm_zero}  NaN prices {pm_nan}")
print(f"RTH bars (09:30-16:00 ET):        {rth_bars:,}  zero-volume {rth_zero}")
print(f"first-hour bars (09:30-10:30 ET): zero-volume {fh_zero}")