"""scripts/fetch_minute_db.py: 1-minute bars from the TimescaleDB `bars` table into data/minute/<SYM>_1m.csv.

    DATABASE_URL=... python scripts/fetch_minute_db.py --from 2026-08-01 SPY QQQ NVDA ...
    DATABASE_URL=... python scripts/fetch_minute_db.py --from 2026-08-01 --top 20 --rank-month 2026-10

The connection string comes ONLY from the DATABASE_URL environment variable: this script never opens a
.env file, and never prints the URL. The session is read-only (default_transaction_read_only=on).

`--top N --rank-month YYYY-MM` picks the N tickers with the highest median daily dollar volume in that
month (ohlcv_daily), so the universe is fixed by a rule chosen before any result is seen.

Bars are kept from 04:00 to 16:00 America/New_York (the rule needs the pre-market for "new low of the
day"; bars not on a whole minute, which are snapshots of a forming bar, are dropped); timestamps are written as UTC without a zone, like the other desk CSVs. Only closed bars exist in
the table, so nothing here can peek.
"""
import argparse, csv, io, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SYMBOL = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


def psql_csv(sql, url):
    env = {"PATH": "/usr/bin:/bin", "PGOPTIONS": "-c default_transaction_read_only=on"}
    r = subprocess.run(["psql", url, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-c", f"\\copy ({sql}) to stdout csv header"],
                       env=env, capture_output=True, text=True)
    if r.returncode:
        sys.exit("psql failed: " + r.stderr.strip().replace(url, "<DATABASE_URL>"))
    return list(csv.DictReader(io.StringIO(r.stdout)))


def top_tickers(n, month, url):
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        sys.exit("--rank-month must be YYYY-MM")
    rows = psql_csv(f"select ticker, percentile_cont(0.5) within group (order by close*volume) as dv "
                    f"from ohlcv_daily where to_char(date, 'YYYY-MM') = '{month}' "
                    f"group by ticker order by dv desc limit {int(n)}", url)
    return [r["ticker"] for r in rows]


def fetch(symbol, start, url):
    sql = (f"select (ts at time zone 'UTC') as ts, open, high, low, close, volume from bars "
           f"where timeframe = '1m' and symbol = '{symbol}' and ts >= '{start}' and date_trunc('minute', ts) = ts "
           f"and (ts at time zone 'America/New_York')::time >= '04:00' "
           f"and (ts at time zone 'America/New_York')::time < '16:00' order by ts")
    return psql_csv(sql, url)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("symbols", nargs="*")
    ap.add_argument("--from", dest="start", required=True, help="YYYY-MM-DD (UTC)")
    ap.add_argument("--top", type=int, default=0)
    ap.add_argument("--rank-month", default="")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "minute"))
    a = ap.parse_args(argv)
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("set DATABASE_URL in the environment (this script never reads .env files)")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.start):
        sys.exit("--from must be YYYY-MM-DD")
    symbols = list(a.symbols) + (top_tickers(a.top, a.rank_month, url) if a.top else [])
    bad = [s for s in symbols if not SYMBOL.match(s)]
    if bad or not symbols:
        sys.exit(f"bad or no symbols: {bad}")
    os.makedirs(a.out, exist_ok=True)
    for s in dict.fromkeys(symbols):
        rows = fetch(s, a.start, url)
        path = os.path.join(a.out, f"{s}_1m.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["timestamp", "open", "high", "low", "close", "volume"])
            for r in rows:
                w.writerow([r["ts"], r["open"], r["high"], r["low"], r["close"], r["volume"]])
        print(f"{s}: {len(rows)} bars -> {os.path.relpath(path, ROOT)}")


if __name__ == "__main__":
    main()
