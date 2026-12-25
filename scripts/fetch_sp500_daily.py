"""scripts/fetch_sp500_daily.py: daily bars for today's S&P 500 members from the DB, one long file. No orders.

    DATABASE_URL=... python scripts/fetch_sp500_daily.py      # -> data/sp500_daily.csv

Columns: date (first, so the agent sandbox can cut it at the exam date like every other file), ticker, open, high,
low, close, volume. From 1999-01-01 (a year of warm-up before 2000). Members: data/sp500_members.csv.
This file includes the exam period on purpose: the desk manager's single exam run needs it. Agents only ever
get a copy cut before 2026-11-01 (scripts/local_agent.sh LOCAL_AGENT_DATA_BEFORE).
Same survivorship caveat as backtests/sweep.py: today's members, no delisted names.
"""
import argparse, os, re, subprocess, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.sweep import TICKER, members  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="1999-01-01")
    ap.add_argument("--out", default=os.path.join(ROOT, "data", "sp500_daily.csv"))
    a = ap.parse_args()
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("set DATABASE_URL in the environment (this script never reads .env files)")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", a.start):
        sys.exit("--start must be YYYY-MM-DD")
    tickers = [t for t in members() if TICKER.match(t)]
    lst = ",".join("'" + t + "'" for t in tickers)
    sql = (f"select date, ticker, open, high, low, close, volume from public.ohlcv_daily "
           f"where ticker in ({lst}) and date >= '{a.start}' order by date, ticker")
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "PGOPTIONS": "-c default_transaction_read_only=on"}
    tmp = a.out + ".part"
    with open(tmp, "w") as f:
        r = subprocess.run(["psql", url, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-c", f"\\copy ({sql}) to stdout csv header"],
                           stdout=f, stderr=subprocess.PIPE, text=True, env=env)
    if r.returncode:
        os.remove(tmp)
        sys.exit("psql failed: " + r.stderr.strip().replace(url, "<DATABASE_URL>"))
    os.replace(tmp, a.out)
    with open(a.out) as f:
        n = sum(1 for _ in f) - 1
    print(f"{n} rows, {len(tickers)} tickers -> {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    main()
