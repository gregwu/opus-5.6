"""scripts/fetch_yf.py: regular-session hourly bars from Yahoo Finance via yfinance (no key).

    python scripts/fetch_yf.py --symbol SOXL              # -> data/SOXL_1h_rth.csv

Yahoo serves 1h bars for about the last 730 days. With prepost=False they start at 9:30 ET
(9:30, 10:30 ... 15:30; the last one is a half hour), the same grid as the paper loop's SOXL file.
Times are written in UTC without a zone, like the other data files. A bar is kept only once
it has closed (start + 1h, or 16:00 ET for the 15:30 bar), so the loop never acts on a partial bar.
"""
import argparse
import pandas as pd


def closed_only(df, now=None):
    """Drop bars that have not finished. df index: tz-aware bar start times."""
    now = now or pd.Timestamp.now(tz="UTC")
    et = df.index.tz_convert("America/New_York")
    end = et + pd.Timedelta(hours=1)
    session_close = et.normalize() + pd.Timedelta(hours=16)
    end = end.where(end <= session_close, session_close)
    return df[end <= now]


def to_desk_format(df):
    df = df.rename(columns=str.lower)[["open", "high", "low", "close", "volume"]]
    df.index = df.index.tz_convert("UTC").tz_localize(None)
    df.index.name = "time"
    return df[~df.index.duplicated(keep="last")].sort_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="SOXL")
    ap.add_argument("--period", default="730d")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    import yfinance as yf  # imported here so tests do not need network or the package
    raw = yf.Ticker(a.symbol).history(period=a.period, interval="1h", prepost=False, auto_adjust=False)
    if raw.empty:
        raise SystemExit(f"yfinance returned no bars for {a.symbol}")
    df = to_desk_format(closed_only(raw))
    out = a.out or f"data/{a.symbol}_1h_rth.csv"
    df.to_csv(out)
    print(f"saved {len(df)} bars to {out}: {df.index[0]} -> {df.index[-1]} UTC")


if __name__ == "__main__":
    main()
