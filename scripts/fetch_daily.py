"""scripts/fetch_daily.py: daily SOXL + SOXX bars from Yahoo Finance via yfinance (no key).

    python scripts/fetch_daily.py                  # -> data/SOXL_SOXX_1d.csv

auto_adjust=True: prices are split- and dividend-adjusted. Columns: close and open (SOXL),
soxx (SOXX close), inner-joined on date. Today's bar is dropped until the 16:00 ET close
has passed, so a rule never acts on a partial day.
"""
import argparse
import pandas as pd


def closed_days(df, now=None):
    """Drop a daily bar whose 16:00 ET session close is still in the future. df index: dates."""
    now = (now or pd.Timestamp.now(tz="UTC")).tz_convert("America/New_York")
    close_time = pd.DatetimeIndex(df.index).tz_localize(None).tz_localize("America/New_York") + pd.Timedelta(hours=16)
    return df[close_time <= now]


def combine(soxl, soxx):
    """Inner join on date: SOXL close/open + SOXX close. Inputs have tz-aware or naive date index."""
    def naive(d):
        d = d.copy()
        idx = pd.DatetimeIndex(d.index)
        d.index = (idx.tz_localize(None) if idx.tz is not None else idx).normalize()
        return d
    a, b = naive(soxl), naive(soxx)
    df = pd.DataFrame({"close": a["Close"], "open": a["Open"]}).join(b["Close"].rename("soxx"), how="inner")
    df.index.name = "date"
    return df.sort_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/SOXL_SOXX_1d.csv")
    a = ap.parse_args()
    import yfinance as yf  # imported here so tests do not need network or the package
    raw = {}
    for sym in ("SOXL", "SOXX"):
        r = yf.Ticker(sym).history(period="max", interval="1d", auto_adjust=True)
        if r.empty:
            raise SystemExit(f"yfinance returned no bars for {sym}")
        raw[sym] = closed_days(r)
        print(f"{sym}: {len(raw[sym])} closed daily bars {raw[sym].index[0].date()} -> {raw[sym].index[-1].date()}")
    df = combine(raw["SOXL"], raw["SOXX"])
    nan = df[df.isna().any(axis=1)]
    print(f"joined rows={len(df)} range {df.index[0].date()} -> {df.index[-1].date()}; NaN rows={len(nan)}")
    if len(nan):
        print(nan)
        df = df.dropna()  # Yahoo sometimes serves an empty row for the latest day
        print(f"dropped NaN rows -> {len(df)} rows, last {df.index[-1].date()}")
    for col in ("close", "soxx"):
        r = df[col].pct_change()
        jumps = r[r.abs() > 0.40]
        print(f"{col}: |1-day return| > 40%: {len(jumps)}" + ("".join(f"\n  {d.date()} {v:+.1%}" for d, v in jumps.items())))
    df.to_csv(a.out)
    print(f"saved {len(df)} rows to {a.out}")


if __name__ == "__main__":
    main()
