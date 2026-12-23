"""scripts/fetch_funding.py: Binance USD-M funding rates from the public monthly archive (no API key),
merged onto an hourly price file as a 'funding' column.

    python scripts/fetch_funding.py --symbol ETHUSDT --prices data/ETHUSDT_1h.csv --start 2024-09

Source: https://data.binance.vision/data/futures/um/monthly/fundingRate/<SYMBOL>/
(the archive works where fapi.binance.com answers HTTP 451). A month appears only after it ends,
so the output stops at the last published funding settlement.

No peeking: a rate settled at time T is placed on the hour bar that opens at floor(T) and carried
forward until the next settlement. The bar opening at T closes at T+1h, after the rate was known.
Rows before the first or after the last covered settlement interval are dropped, never filled.
"""
import argparse, io, os, urllib.error, urllib.request, zipfile
import pandas as pd

BASE = "https://data.binance.vision/data/futures/um/monthly/fundingRate"


def month_csv(symbol, month):
    url = f"{BASE}/{symbol}/{symbol}-fundingRate-{month}.zip"
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            z = zipfile.ZipFile(io.BytesIO(r.read()))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return pd.read_csv(z.open(z.namelist()[0]))


def to_hourly(funding, index):
    """funding: DataFrame with calc_time (ms), funding_interval_hours, last_funding_rate."""
    f = funding.copy()
    f["t"] = pd.to_datetime(f["calc_time"], unit="ms").dt.floor("h")
    f = f.drop_duplicates("t", keep="last").set_index("t").sort_index()
    rate = f["last_funding_rate"].astype(float).reindex(index, method="ffill")
    end = f.index[-1] + pd.Timedelta(hours=int(f["funding_interval_hours"].iloc[-1]))
    covered = (index >= f.index[0]) & (index < end)
    return rate[covered]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="ETHUSDT")
    ap.add_argument("--prices", default=None, help="hourly price CSV (default data/<SYMBOL>_1h.csv)")
    ap.add_argument("--start", default="2024-09")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    prices = a.prices or f"data/{a.symbol}_1h.csv"
    out = a.out or f"data/{a.symbol}_1h_funding.csv"

    frames, missing = [], []
    for m in pd.period_range(a.start, pd.Timestamp.now(tz="UTC").tz_localize(None), freq="M"):
        df = month_csv(a.symbol, str(m))
        (frames.append(df) if df is not None else missing.append(str(m)))
    if not frames:
        raise SystemExit("no funding months found")
    funding = pd.concat(frames, ignore_index=True)
    raw_out = f"data/{a.symbol}_funding_raw.csv"
    funding.to_csv(raw_out, index=False)

    px = pd.read_csv(prices, index_col=0, parse_dates=True)
    rate = to_hourly(funding, px.index)
    merged = px.loc[rate.index].assign(funding=rate)
    merged.to_csv(out)
    print(f"funding settlements: {len(funding)} saved to {raw_out}; months not published: {missing or 'none'}")
    print(f"saved {len(merged)} hourly rows to {out}: {merged.index[0]} -> {merged.index[-1]}"
          f" | NaN funding: {int(merged['funding'].isna().sum())}")


if __name__ == "__main__":
    main()
