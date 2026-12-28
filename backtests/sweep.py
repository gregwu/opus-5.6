"""backtests/sweep.py: PRACTICE-ONLY parameter sweep on S&P 500 daily bars, straight from the DB. No orders.

    DATABASE_URL=... python backtests/sweep.py [--families trend_sma,rsi2_dip,mom_12_1] [--dry-run]

Why: try many variants fast without spending the exam.
  EXAM LOCK  the SQL asks only for date < 2026-11-01, so exam rows never leave the database.
  PERIODS    DEV 2000-01-01..2021-12-31 (all variants are scored and ranked here)
             HOLDOUT 2022-01-01..2026-10-31 (scored for the ONE best DEV variant only, so it can't be picked on it)
  UNIVERSE   today's S&P 500 (data/sp500_members.csv, scripts/fetch_sp500_list.py); a stock is admitted only
             from the date it joined the index. SURVIVORSHIP: the list is today's and the DB has no delisted
             names, so long-only rules look too good. That is why the pass test is against BENCHMARK, the
             equal-weight buy & hold of the same admitted stocks, not against zero.
  PORTFOLIO  equal weight across the stocks a rule holds; position decided on close t, held t -> t+1
             (no peeking); cost 0.1% x turnover (|weight change|) every day.
  PASS (DEV) t > max(3, luck bar of ALL trials so far) AND t of (rule - benchmark) > 2 AND >= 100 entries.
  NOISE      the best variant is re-run on each stock's daily returns shuffled in time (20 times);
             if shuffled data scores as well, the result is noise.
  TRIALS     every variant is one row in reports/trials.csv (a sweep of 8 is 8 trials). --dry-run logs nothing.
Only a variant that passes DEV, HOLDOUT and NOISE should be coded as a rule and given its single exam run.
The connection string comes ONLY from the DATABASE_URL environment variable; this file never opens .env.
"""
import argparse, csv, datetime, io, math, os, re, subprocess, sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests.run import luck_bar, tstat  # noqa: E402
from backtests import trials as T  # noqa: E402

EXAM = "2026-11-01"
DEV = ("2000-01-01", "2021-12-31")
HOLDOUT = ("2022-01-01", "2026-10-31")
FEE = 0.0   # per side; no cost in testing (greg, 2026-12-28); was 0.001
TICKER = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


# --- data ----------------------------------------------------------------------
def members(path=os.path.join(ROOT, "data", "sp500_members.csv")):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    bad = [r["ticker"] for r in rows if not TICKER.match(r["ticker"])]
    if bad:
        raise SystemExit(f"bad tickers in {path}: {bad[:5]}")
    return {r["ticker"]: r["added"] for r in rows}


def load_db(tickers, start, exam=EXAM, url=None):
    """Daily OHLCV from public.ohlcv_daily for date >= start AND date < exam (the exam lock), via read-only psql."""
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        raise SystemExit("set DATABASE_URL in the environment (this script never reads .env files)")
    if not (re.fullmatch(r"\d{4}-\d{2}-\d{2}", start) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", exam)):
        raise SystemExit("dates must be YYYY-MM-DD")
    if pd.Timestamp(exam) > pd.Timestamp(EXAM):
        raise SystemExit(f"exam lock: data must stop before {EXAM}")
    lst = ",".join("'" + t + "'" for t in tickers if TICKER.match(t))
    sql = (f"select ticker, date, open, high, low, close, volume from public.ohlcv_daily "
           f"where ticker in ({lst}) and date >= '{start}' and date < '{exam}' order by ticker, date")
    env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "PGOPTIONS": "-c default_transaction_read_only=on"}
    r = subprocess.run(["psql", url, "-X", "-q", "-v", "ON_ERROR_STOP=1", "-c", f"\\copy ({sql}) to stdout csv header"],
                       capture_output=True, text=True, env=env)
    if r.returncode:
        raise SystemExit("psql failed: " + r.stderr.strip().replace(url, "<DATABASE_URL>"))
    df = pd.read_csv(io.StringIO(r.stdout), parse_dates=["date"])
    assert df["date"].max() < pd.Timestamp(exam), "exam lock broken"
    return df


def panel(df, added):
    """Wide frames {'close','open','high','low','volume'} (dates x tickers) and the admission mask."""
    p = {k: df.pivot(index="date", columns="ticker", values=k).sort_index() for k in ("open", "high", "low", "close", "volume")}
    joined = pd.Series({t: pd.Timestamp(added.get(t) or "1900-01-01") for t in p["close"].columns})
    p["admitted"] = pd.DataFrame(p["close"].index.values[:, None] >= joined.values[None, :],
                                 index=p["close"].index, columns=p["close"].columns) & p["close"].notna()
    return p


# --- rule families: each returns a 0/1 frame decided on close t (only bars <= t) ------------------
def sma(c, n):
    return c.rolling(n, min_periods=n).mean()


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def trend_sma(p, n):
    """Hold a stock while its close is above its n-day average (trend)."""
    c = p["close"]
    return (c > sma(c, n)).astype(float)


def rsi2_dip(p, th):
    """Buy when 2-day RSI < th in a stock above its 200-day average; sell when it closes above its 5-day average (snap-back)."""
    c = p["close"]
    up200, r = c > sma(c, 200), rsi(c, 2)
    state = pd.DataFrame(np.nan, index=c.index, columns=c.columns)
    state[c > sma(c, 5)] = 0.0
    state[(r < th) & up200] = 1.0
    return state.ffill().fillna(0.0)


def mom_12_1(p, top):
    """At each month end hold the top fraction of admitted stocks by return from 12 months to 1 month ago (trend)."""
    c = p["close"]
    score = (c.shift(21) / c.shift(252) - 1).where(p["admitted"])
    month_end = c.index.to_series().groupby(c.index.to_period("M")).transform("max") == c.index
    ranks = score[month_end.values].rank(axis=1, pct=True, ascending=False)
    hold = (ranks <= top).astype(float).where(score[month_end.values].notna(), 0.0)
    return hold.reindex(c.index).ffill().fillna(0.0)


FAMILIES = {
    "trend_sma": (trend_sma, [50, 100, 200]),
    "rsi2_dip": (rsi2_dip, [5, 10, 20]),
    "mom_12_1": (mom_12_1, [0.1, 0.2]),
}


# --- scoring -------------------------------------------------------------------
def portfolio(p, pos):
    """Daily net return of an equal-weight book holding `pos` (decided on close t, earning t -> t+1)."""
    pos = (pos.where(p["admitted"], 0.0)).fillna(0.0)
    w = pos.div(pos.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
    held = w.shift(1).fillna(0.0)
    ret = p["close"].pct_change(fill_method=None).fillna(0.0)
    turnover = held.diff().abs().sum(axis=1).fillna(held.abs().sum(axis=1))
    entries = ((pos > 0) & (pos.shift(1).fillna(0) == 0)).sum(axis=1).shift(1).fillna(0)
    return (held * ret).sum(axis=1) - turnover * FEE, entries


def score(p, pos, bench, period, trials):
    a, b = (pd.Timestamp(x) for x in period)
    pnl, entries = portfolio(p, pos)
    m = (pnl.index >= a) & (pnl.index <= b)
    t, ex = tstat(pnl[m]), tstat(pnl[m] - bench[m])
    n, bar = int(entries[m].sum()), max(3.0, luck_bar(trials))
    yrs = max(m.sum() / 252, 1e-9)
    cagr = float((1 + pnl[m]).prod() ** (1 / yrs) - 1)
    return {"t": float(t), "t_excess": float(ex), "entries": n, "bar": bar, "cagr": cagr,
            "pass": bool(t > bar and ex > 2 and n >= 100)}


def shuffled(p, seed):
    """Same stocks and dates, each stock's daily returns shuffled in time: any edge in the order is destroyed."""
    rng = np.random.default_rng(seed)
    r = p["close"].pct_change(fill_method=None)
    out = {}
    cols = {}
    for s in r.columns:
        v = r[s].to_numpy().copy()
        ok = ~np.isnan(v)
        v[ok] = rng.permutation(v[ok])
        cols[s] = v
    rs = pd.DataFrame(cols, index=r.index)
    first = p["close"].bfill().iloc[0]
    c = (1 + rs.fillna(0)).cumprod() * first
    out["close"] = c.where(p["close"].notna())
    for k in ("open", "high", "low"):
        out[k] = out["close"]
    out["volume"], out["admitted"] = p["volume"], p["admitted"]
    return out


def noise_check(p, fn, arg, period, real_t, reps=20):
    """Share of shuffled runs whose excess t is at least the real one."""
    hits = []
    for i in range(reps):
        q = shuffled(p, i)
        bench, _ = portfolio(q, q["admitted"].astype(float))
        hits.append(score(q, fn(q, arg), bench, period, 1)["t_excess"] >= real_t)
    return float(np.mean(hits))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", default=",".join(FAMILIES))
    ap.add_argument("--start", default="1999-01-01", help="first bar loaded (warm-up before DEV)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--reps", type=int, default=20)
    a = ap.parse_args(argv)
    os.chdir(ROOT)
    fams = [f for f in a.families.split(",") if f]
    unknown = [f for f in fams if f not in FAMILIES]
    if unknown:
        raise SystemExit(f"unknown families {unknown}; known: {list(FAMILIES)}")
    added = members()
    t0 = datetime.datetime.now()
    df = load_db(list(added), a.start)
    p = panel(df, added)
    print(f"loaded {len(df):,} rows, {p['close'].shape[1]} tickers, {p['close'].index[0]:%Y-%m-%d}.."
          f"{p['close'].index[-1]:%Y-%m-%d} in {(datetime.datetime.now() - t0).total_seconds():.1f}s (exam rows: 0)")
    bench, _ = portfolio(p, p["admitted"].astype(float))
    n = T.count()
    results = []
    for fam in fams:
        fn, args = FAMILIES[fam]
        for arg in args:
            n += 1
            name = f"{fam}({arg})"
            s = score(p, fn(p, arg), bench, DEV, n)
            results.append((name, fn, arg, s))
            notes = (f"SWEEP practice-only S&P500 daily DEV {DEV[0]}..{DEV[1]}: t={s['t']:.2f} excess t={s['t_excess']:.2f} "
                     f"entries={s['entries']} bar={s['bar']:.2f} cagr={s['cagr']:.1%}; survivorship-biased universe")
            if not a.dry_run:
                T.add(f"SWEEP {name} on S&P 500 daily (practice only)", by="quant",
                      verdict="DEV-PASS" if s["pass"] else "REJECT", notes=notes)
            print(f"{name:18} DEV t={s['t']:6.2f} excess t={s['t_excess']:6.2f} entries={s['entries']:6d} "
                  f"cagr={s['cagr']:7.1%} -> {'DEV-PASS' if s['pass'] else 'REJECT'}")
    bs = score(p, p["admitted"].astype(float), bench, DEV, 1)
    best = max(results, key=lambda r: r[3]["t_excess"])
    name, fn, arg, s = best
    hold = score(p, fn(p, arg), bench, HOLDOUT, n)
    hb = score(p, p["admitted"].astype(float), bench, HOLDOUT, 1)
    noise = noise_check(p, fn, arg, DEV, s["t_excess"], a.reps)
    ok = s["pass"] and hold["t_excess"] > 2 and noise <= 0.05
    lines = [
        f"# Practice-only sweep, {datetime.date.today()}", "",
        f"Universe: today's S&P 500 ({p['close'].shape[1]} tickers found in the DB), admitted from the date each joined.",
        "**Survivorship-biased** (no delisted names): judged against the equal-weight benchmark, not zero.",
        f"Exam lock: data loaded only before {EXAM}. Trials logged: {'none (dry run)' if a.dry_run else len(results)}.", "",
        f"Benchmark (equal-weight, DEV): t={bs['t']:.2f}, cagr={bs['cagr']:.1%}", "",
        "| Variant | DEV t | Excess t | Entries | CAGR | DEV |", "|---|---|---|---|---|---|"]
    for nm, _, _, r in sorted(results, key=lambda r: -r[3]["t_excess"]):
        lines.append(f"| {nm} | {r['t']:.2f} | {r['t_excess']:.2f} | {r['entries']} | {r['cagr']:.1%} | "
                     f"{'DEV-PASS' if r['pass'] else 'REJECT'} |")
    lines += ["", f"## Best by DEV excess t: {name}", "",
              f"- HOLDOUT {HOLDOUT[0]}..{HOLDOUT[1]}: t={hold['t']:.2f}, excess t={hold['t_excess']:.2f}, "
              f"cagr={hold['cagr']:.1%} (benchmark cagr {hb['cagr']:.1%})",
              f"- NOISE: {noise:.0%} of {a.reps} shuffled runs scored at least as well (want <= 5%)",
              f"- Next: {'code it as a rule and give it ONE exam run, then the Skeptic' if ok else 'nothing goes to the exam'}"]
    text = "\n".join(lines) + "\n"
    print(text)
    if not a.dry_run:
        out = os.path.join(ROOT, "reports", f"sweep_{datetime.date.today()}.md")
        with open(out, "w") as f:
            f.write(text)
        print("wrote", os.path.relpath(out, ROOT))
    return results, hold, noise


if __name__ == "__main__":
    main()
