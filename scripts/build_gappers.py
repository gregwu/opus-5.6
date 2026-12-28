#!/usr/bin/env python3
"""Build data/gappers/ for premarket_movers: rustish's small-cap gapper list with its minute bars (greg, 2026-12-28).

The list is rustish's `gappers` universe (strategy_eval.rs gapper_picks), same SQL, read-only on stock_db: per day the
top 5 US common stocks (ticker ^[A-Z]{1,4}$) with gap = 09:30 open / previous close - 1 between +10% and +300%,
previous close $2-20, previous volume >= 50,000, previous session at most 5 days back, open inside the day's low-high.
Practice days only (2024-04-01 .. 2026-10-31): the exam starts 2026-11-01 and is never written here.

SELECTED BY THE 09:30 OPEN: a pre-market rule cannot know this list before 09:30 ET. Use it for what happens from
09:30 on (rustish trades it from 09:30), or to describe the pre-market of stocks that went on to gap.

Writes:
  data/gappers/gapper_days.csv   date, ticker, rank, prev_close, prev_volume, open, gap_open, and from the minute bars
                                 the pre-market as of the close of the 09:29 ET bar (last trade, its ET time, gap,
                                 volume, bar count). has_bars = 0 when the cache has no bars for that day.
                                 open_1m = the minute bars' 09:30 ET open; scale_ok = 1 when it is within 5% of
                                 the daily open. USE ONLY scale_ok = 1 rows: the rest mix price scales (a split in
                                 one source only) or carry bad prints.
  data/gappers/bars_1m.csv.gz    1-minute bars of each gapper day, 04:00-16:00 ET: ticker, timestamp (UTC bar START,
                                 as data/minute_sip), open, high, low, close, volume. SIP, from rustish's cache.
  data/gappers/daily.csv         ticker, date, OHLCV: the 60 sessions BEFORE each gapper day (the gap day itself is
                                 left out: its close is in the future at 09:30).

Usage: .venv/bin/python scripts/build_gappers.py [FROM] [TO]
"""
import io
import os
import subprocess
import sys
import urllib.parse

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
CACHE = os.environ.get("DESK_BAR_CACHE", "/home/greg/git/rustish/trading-platform/data/alpaca_1m")
OUT = os.path.join(ROOT, "data", "gappers")
EXAM = "2026-11-01"
TOP, MIN_GAP, MAX_GAP, MIN_PRICE, MAX_PRICE, MIN_PREV_VOLUME = 5, 0.10, 3.0, 2.0, 20.0, 50_000
HISTORY = 60

PICKS_SQL = """
WITH d AS (
  SELECT ticker, date, open, high, low,
         lag(close) OVER (PARTITION BY ticker ORDER BY date) AS pc,
         lag(volume) OVER (PARTITION BY ticker ORDER BY date) AS pv,
         lag(date) OVER (PARTITION BY ticker ORDER BY date) AS pd
    FROM ohlcv_daily
   WHERE date BETWEEN '{frm}'::date - 10 AND '{to}' AND ticker ~ '^[A-Z]{{1,4}}$'),
g AS (
  SELECT date, ticker, pc, pv, open, open / pc - 1 AS gap FROM d
   WHERE date BETWEEN '{frm}' AND '{to}' AND pc BETWEEN {lo} AND {hi} AND open / pc - 1 >= {gap}
     AND open / pc - 1 <= {maxgap} AND date - pd <= 5 AND pv >= {pv} AND open BETWEEN low AND high)
SELECT * FROM (
  SELECT date, ticker, row_number() OVER (PARTITION BY date ORDER BY gap DESC) AS rank,
         pc AS prev_close, pv AS prev_volume, open, gap AS gap_open FROM g) x
 WHERE rank <= {top} ORDER BY date, rank
"""

HISTORY_SQL = """
WITH p AS (SELECT * FROM UNNEST('{{{days}}}'::date[], '{{{tickers}}}'::text[]) AS p(date, ticker))
SELECT DISTINCT o.ticker, o.date, o.open, o.high, o.low, o.close, o.volume
  FROM p CROSS JOIN LATERAL (
       SELECT * FROM ohlcv_daily h WHERE h.ticker = p.ticker AND h.date < p.date ORDER BY h.date DESC LIMIT {n}) o
 ORDER BY o.ticker, o.date
"""


def psql(sql):
    """Run one read-only query on stock_db; the URL never reaches argv or the output."""
    import desk_manager as M
    u = urllib.parse.urlparse(M.db_url())
    env = dict(os.environ, PGHOST=u.hostname or "", PGPORT=str(u.port or 5432),
               PGUSER=urllib.parse.unquote(u.username or ""), PGPASSWORD=urllib.parse.unquote(u.password or ""),
               PGDATABASE=u.path.lstrip("/"), PGOPTIONS="-c default_transaction_read_only=on")
    r = subprocess.run(["psql", "-X", "-v", "ON_ERROR_STOP=1", "--csv", "-f", "-"], input=sql, env=env,
                       capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"psql failed: {r.stderr.strip()[-500:]}")
    return pd.read_csv(io.StringIO(r.stdout), dtype={"ticker": str}, keep_default_na=False)   # tickers NA, NAN


def day_bars(ticker, day):
    """The 04:00-16:00 ET 1m bars of one day from rustish's cache, or None. Index: UTC bar start (naive)."""
    path = os.path.join(CACHE, ticker, f"{day[:7]}.parquet")
    if not os.path.exists(path):
        return None
    d = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close", "volume"])
    ts = pd.to_datetime(d.pop("ts"), unit="s", utc=True)
    ny = ts.dt.tz_convert("America/New_York")
    m = (ny.dt.strftime("%Y-%m-%d") == day) & (ny.dt.hour * 60 + ny.dt.minute >= 240) & (ny.dt.hour < 16)
    if not m.any():
        return None
    d = d[m.values]
    d.index = pd.Index(ts[m].dt.tz_localize(None).values, name="timestamp")
    return d


def premarket(d, prev_close, day_open):
    """As of the close of the 09:29 ET bar: last pre-market trade, its ET time, gap vs prior close, volume, bars.
    Also the minute bars' own 09:30 open, and scale_ok: it is within 5% of the daily table's open (else the two
    sources are on different price scales, e.g. a split adjusted in one only, or the minute feed has bad prints)."""
    ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
    mins = ny.hour * 60 + ny.minute
    pm = d[mins < 570]
    traded = pm[pm.volume > 0]
    first = d[mins == 570]
    open_1m = float(first.open.iloc[0]) if len(first) else None
    out = {"open_1m": open_1m, "scale_ok": int(open_1m is not None and abs(open_1m / day_open - 1) <= 0.05)}
    if traded.empty:
        return out | {"pm_last": None, "pm_last_et": None, "gap_pm": None, "pm_volume": 0.0, "pm_bars": 0}
    last_at = traded.index[-1].tz_localize("UTC").tz_convert("America/New_York")
    return out | {"pm_last": float(traded.close.iloc[-1]), "pm_last_et": last_at.strftime("%H:%M"),
                  "gap_pm": float(traded.close.iloc[-1] / prev_close - 1), "pm_volume": float(pm.volume.sum()),
                  "pm_bars": int(len(traded))}


def main(frm="2024-04-01", to="2026-10-31"):
    if to >= EXAM:
        raise SystemExit(f"practice only: TO must be before {EXAM}")
    os.makedirs(OUT, exist_ok=True)
    picks = psql(PICKS_SQL.format(frm=frm, to=to, lo=MIN_PRICE, hi=MAX_PRICE, gap=MIN_GAP, maxgap=MAX_GAP,
                                  pv=MIN_PREV_VOLUME, top=TOP))
    picks["date"] = picks["date"].astype(str)
    rows, frames = [], []
    for r in picks.itertuples(index=False):
        d = day_bars(r.ticker, r.date)
        row = r._asdict() | {"has_bars": int(d is not None)}
        if d is not None:
            row |= premarket(d, r.prev_close, r.open)
            frames.append(d.assign(ticker=r.ticker).reset_index())
        rows.append(row)
    days = pd.DataFrame(rows)
    days.to_csv(os.path.join(OUT, "gapper_days.csv"), index=False, float_format="%.6g")
    bars = pd.concat(frames)[["ticker", "timestamp", "open", "high", "low", "close", "volume"]]
    bars.to_csv(os.path.join(OUT, "bars_1m.csv.gz"), index=False, float_format="%.6g", compression="gzip")
    hist = psql(HISTORY_SQL.format(days=",".join(picks.date), tickers=",".join(picks.ticker), n=HISTORY))
    hist.to_csv(os.path.join(OUT, "daily.csv"), index=False, float_format="%.6g")
    have = days[days.has_bars == 1]
    print(f"gapper days {len(days)} on {days.date.nunique()} dates, {days.ticker.nunique()} tickers; "
          f"with bars {len(have)} (missing {len(days) - len(have)}); minute rows {len(bars):,}; daily rows {len(hist):,}")
    ok = have[have.scale_ok == 1]
    print(f"scale_ok (minute 09:30 open within 5% of the daily open): {len(ok)} of {len(have)}; on those, pre-market gap"
          f" within 3 points of the open gap on {((ok.gap_pm - ok.gap_open).abs() < 0.03).mean():.0%}")
    print(f"pre-market trade by 09:29 ET: {have.pm_last.notna().sum()} of {len(have)}; "
          f"median pre-market volume {have.pm_volume.median():,.0f} shares")


if __name__ == "__main__":
    main(*sys.argv[1:3])
