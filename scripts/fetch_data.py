"""scripts/fetch_data.py: download real public hourly klines (no API key) and report gaps.

    python scripts/fetch_data.py --symbol BTCUSDT --interval 1h --start 2024-09-01

If api.binance.com answers HTTP 451 (region block), use Binance's public market-data mirror:
    python scripts/fetch_data.py --url https://data-api.binance.vision/api/v3/klines
"""
import argparse, csv, json, time, urllib.request
import pandas as pd

URL = "https://api.binance.com/api/v3/klines"

ap = argparse.ArgumentParser()
ap.add_argument("--symbol", default="BTCUSDT")
ap.add_argument("--interval", default="1h")
ap.add_argument("--start", default="2024-09-01")
ap.add_argument("--out", default=None)
ap.add_argument("--url", default=URL, help="klines endpoint")
a = ap.parse_args()
start = int(pd.Timestamp(a.start, tz="UTC").timestamp() * 1000)
rows = []
while True:
    q = f"{a.url}?symbol={a.symbol}&interval={a.interval}&startTime={start}&limit=1000"
    with urllib.request.urlopen(q, timeout=30) as r:
        batch = json.load(r)
    if not batch:
        break
    rows += batch
    start = batch[-1][0] + 1
    if len(batch) < 1000:
        break
    time.sleep(0.2)
df = pd.DataFrame(rows, columns=["open_time", "open", "high", "low", "close", "volume", "close_time",
                                 "qv", "trades", "tb", "tq", "ig"])
df = df[df["close_time"] < time.time() * 1000]  # drop the bar still forming
df["time"] = pd.to_datetime(df["open_time"], unit="ms")
df = df.set_index("time")[["open", "high", "low", "close", "volume"]].astype(float)
df = df[~df.index.duplicated()]
out = a.out or f"data/{a.symbol}_{a.interval}.csv"
df.to_csv(out)
full = pd.date_range(df.index[0], df.index[-1], freq=a.interval.replace("h", "h"))
print(f"saved {len(df)} bars to {out}; missing bars: {len(full.difference(df.index))}")
for m in full.difference(df.index)[:100]:
    print("MISSING", m)
