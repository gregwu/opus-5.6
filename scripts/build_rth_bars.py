"""scripts/build_rth_bars.py: regular-hours N-minute bars from rustish's 1-minute SIP cache (read only).

    python scripts/build_rth_bars.py SOXL 30 [--cache DIR] [--out data/SOXL_30m_rth.csv]
    python scripts/build_rth_bars.py AAPL 1 --extended --before 2026-11-01 --out data/minute_sip/AAPL_1m.csv

--extended: the raw 1-minute bars from 04:00 to 16:00 New York (pre-market + regular), not resampled, index
'timestamp' in UTC like data/minute/ (for backtests/fast_drop.py). --before DATE: drop every bar on or after
DATE (New York date) when the file is built, e.g. a practice-only file that holds no exam rows at all.

Source: rustish's Alpaca SIP minute cache, one Parquet file per symbol-month (default
/home/greg/git/rustish/trading-platform/data/alpaca_1m/<SYM>/<YYYY-MM>.parquet; for SOXL it starts 2022-03).
Only 09:30-16:00 New York minutes are used. Each bar is labelled by its START time in UTC without a zone, like
data/SOXL_1h_rth.csv: the 09:30 ET bar of a winter day is '14:30:00'. A rule decides at a bar's CLOSE, so it
may use the bar labelled t only from t + N minutes on; the backtester trades on the next bar.
A month whose file is still being written in rustish (a '.through' marker) is used up to what it holds.
Columns: time, open, high, low, close, volume.
"""
import argparse, glob, os, sys
import pandas as pd
import pyarrow.parquet as pq

CACHE = "/home/greg/git/rustish/trading-platform/data/alpaca_1m"


def minute_bars(sym, cache=CACHE):
    files = sorted(glob.glob(os.path.join(cache, sym.upper(), "*.parquet")))
    if not files:
        raise SystemExit(f"no cached minute bars for {sym} in {cache}")
    df = pd.concat([pq.read_table(f, columns=["ts", "open", "high", "low", "close", "volume"]).to_pandas() for f in files])
    df.index = pd.to_datetime(df.pop("ts"), unit="s", utc=True)
    return df[~df.index.duplicated()].sort_index()


def rth_bars(m, minutes):
    """N-minute bars of the 09:30-16:00 New York session, labelled by their UTC start, no zone."""
    ny = m.tz_convert("America/New_York")
    t = ny.index.hour * 60 + ny.index.minute
    ny = ny[(t >= 570) & (t < 960)]
    # bins anchored at 09:30 each day, so 30-minute bars are 09:30, 10:00, ... 15:30 and never cross the close
    day = ny.index.normalize()
    start = day + pd.to_timedelta(570 + ((ny.index.hour * 60 + ny.index.minute - 570) // minutes) * minutes, unit="m")
    g = ny.groupby(start)
    out = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                        "close": g["close"].last(), "volume": g["volume"].sum()})
    out.index = out.index.tz_convert("UTC").tz_localize(None)
    out.index.name = "time"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("symbol")
    ap.add_argument("minutes", type=int)
    ap.add_argument("--cache", default=CACHE)
    ap.add_argument("--out")
    ap.add_argument("--extended", action="store_true")
    ap.add_argument("--before")
    a = ap.parse_args(argv)
    if 390 % a.minutes:
        sys.exit("minutes must divide the 390-minute session (e.g. 5, 10, 15, 30, 65, 78, 130, 195)")
    out = a.out or os.path.join(os.path.dirname(__file__), "..", "data", f"{a.symbol.upper()}_{a.minutes}m_rth.csv")
    m = minute_bars(a.symbol, a.cache)
    if a.before:
        m = m[m.index.tz_convert("America/New_York").normalize().tz_localize(None) < pd.Timestamp(a.before)]
    if a.extended:
        if a.minutes != 1:
            sys.exit("--extended writes 1-minute bars only")
        ny = m.index.tz_convert("America/New_York")
        t = ny.hour * 60 + ny.minute
        bars = m[(t >= 240) & (t < 960)].copy()
        bars.index = bars.index.tz_localize(None)
        bars.index.name = "timestamp"
    else:
        bars = rth_bars(m, a.minutes)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bars.to_csv(out)
    print(f"{out}: {len(bars)} bars, {bars.index[0]} .. {bars.index[-1]}")


if __name__ == "__main__":
    main()
