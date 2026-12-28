"""backtests/web_tests_2026_12_28.py: two strategies from published research, settings fixed BEFORE any result.

    .venv/bin/python backtests/web_tests_2026_12_28.py          # prints the tables; --log adds the trials

Both are scored at zero cost (the desk's rule since greg, 2026-12-28) and, for information, at 0.1% per side. The
verdict uses the desk's rule: no cost, t > max(3, luck bar) in EACH practice half, >= 100 trades a half; for
the panel also excess t > 2 vs the equal-weight benchmark in each half. Practice only: nothing on or after 2026-11-01.

R1 SHORT-TERM REVERSAL in large caps (de Groot, Huij & Zhou 2010; Jegadeesh 1990): at each week's last close, among
   admitted S&P 500 members, rank by 5-day return; hold the bottom 10% for one week (equal weight). Two universes,
   fixed: the 100 most-traded (60-day median dollar volume, as of the signal day) and all members. Long only.
   Universe caveat: today's members only (survivor-biased), so judged against the equal-weight benchmark too.
R2 MARKET INTRADAY MOMENTUM (Gao, Han, Li & Zhou, JFE 2018): each day, the return from the prior 15:59 ET close to
   the 09:59 ET bar's close (the first half hour, overnight included) gives the sign; trade that sign from the 15:30
   ET bar's open to the 15:59 ET bar's close. SPY, QQQ, IWM (the desk's index ETFs). Long and short, as in the paper.
"""
import os, sys
import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
from backtests import sweep as SW              # noqa: E402
from backtests.run import luck_bar, tstat      # noqa: E402

EXAM = pd.Timestamp("2026-11-01")
HALVES = {"H1": ("2024-04-01", "2025-06-30"), "H2": ("2025-07-01", "2026-10-31")}
FEE = 0.001   # only for the information column: the desk tests with no cost since 2026-12-28


# --- R1: weekly reversal on the S&P 500 panel ---------------------------------------------------------------
def reversal(p, top_n):
    c, v = p["close"], p["volume"]
    adm = p["admitted"]
    dv = (c * v).rolling(60, min_periods=40).median().where(adm)
    week_end = c.index.to_series().groupby(c.index.to_period("W")).transform("max") == c.index
    r5 = (c / c.shift(5) - 1).where(adm)
    hold = pd.DataFrame(np.nan, index=c.index, columns=c.columns)
    for d in c.index[week_end.values]:
        uni = dv.loc[d].dropna()
        if top_n:
            uni = uni.nlargest(top_n)
        x = r5.loc[d, uni.index].dropna()
        if len(x) < 10:
            continue
        losers = x.nsmallest(max(1, int(round(len(x) * 0.10)))).index
        row = pd.Series(0.0, index=c.columns)
        row[losers] = 1.0
        hold.loc[d] = row
    return hold.ffill().fillna(0.0)


def panel_halves(p, pos, fee):
    SW.FEE = fee
    pnl, entries = SW.portfolio(p, pos)
    bench, _ = SW.portfolio(p, p["admitted"].astype(float))
    out = {}
    for h, (a, b) in HALVES.items():
        m = (pnl.index >= a) & (pnl.index <= b)
        out[h] = {"days": int(m.sum()), "entries": int(entries[m].sum()), "mean_day": float(pnl[m].mean()),
                  "t": float(tstat(pnl[m])), "t_excess": float(tstat(pnl[m] - bench[m])),
                  "cagr": float((1 + pnl[m]).prod() ** (252 / max(m.sum(), 1)) - 1),
                  "bench_cagr": float((1 + bench[m]).prod() ** (252 / max(m.sum(), 1)) - 1)}
    SW.FEE = FEE
    return out


# --- R2: intraday momentum on the index ETFs ----------------------------------------------------------------
def intraday_momentum(sym, fee):
    d = pd.read_csv(os.path.join(ROOT, "data", "minute_sip", f"{sym}_1m.csv"), index_col=0, parse_dates=True)
    d = d[d.index < EXAM]
    ny = d.index.tz_localize("UTC").tz_convert("America/New_York")
    t = ny.hour * 60 + ny.minute
    day = pd.Series(ny.normalize(), index=d.index)
    def at(minute, col):
        m = t == minute
        return pd.Series(d[col].values[m], index=day.values[m]).groupby(level=0).last()
    close1559, c0959, o1530 = at(959, "close"), at(599, "close"), at(930, "open")
    rows = []
    days = close1559.index
    for i in range(1, len(days)):
        dd, prev = days[i], days[i - 1]
        if dd not in c0959.index or dd not in o1530.index:
            continue
        first = c0959[dd] / close1559[prev] - 1
        if first == 0:
            continue
        side = 1.0 if first > 0 else -1.0
        gross = side * (close1559[dd] / o1530[dd] - 1)
        rows.append((dd, sym, gross - 2 * fee))
    return pd.DataFrame(rows, columns=["day", "sym", "net"])


def trade_halves(tr):
    out = {}
    for h, (a, b) in HALVES.items():
        a, b = pd.Timestamp(a), pd.Timestamp(b) + pd.Timedelta(days=1)   # day labels are naive NY dates
        x = tr[(tr.day >= a) & (tr.day < b)]
        daily = x.groupby("day").net.mean()
        out[h] = {"trades": len(x), "mean": float(x.net.mean()), "t": float(tstat(x.net)), "daily_t": float(tstat(daily)),
                  "win": float((x.net > 0).mean())}
    return out


def main(log=False):
    from backtests import trials as T
    n0 = T.count()
    bar = max(3.0, luck_bar(n0 + 3))
    df = pd.read_csv(os.path.join(ROOT, "data", "sp500_daily.csv"), parse_dates=["date"])
    df = df[(df.date >= "2023-01-01") & (df.date < EXAM)]
    p = SW.panel(df, SW.members())
    results = []
    for name, top in (("reversal_weekly_top100", 100), ("reversal_weekly_all", 0)):
        pos = reversal(p, top)
        net, gross = panel_halves(p, pos, FEE), panel_halves(p, pos, 0.0)
        ok = all(gross[h]["t"] > bar and gross[h]["t_excess"] > 2 and gross[h]["entries"] >= 100 for h in HALVES)
        results.append((name, net, gross, ok, "panel"))
    trs = {fee: pd.concat([intraday_momentum(s, fee) for s in ("SPY", "QQQ", "IWM")]) for fee in (FEE, 0.0)}
    net, gross = trade_halves(trs[FEE]), trade_halves(trs[0.0])
    ok = all(gross[h]["t"] > bar and gross[h]["daily_t"] > 2 and gross[h]["trades"] >= 100 for h in HALVES)
    results.append(("intraday_momentum_spy_qqq_iwm", net, gross, ok, "trades"))

    print(f"bar: t > {bar:.2f} in each half (luck bar after {n0 + 3} trials)\n")
    for name, net, gross, ok, kind in results:
        print(name, "PASS" if ok else "REJECT")
        for label, r in (("0.1%/side", net), ("zero cost", gross)):
            for h in HALVES:
                x = r[h]
                if kind == "panel":
                    print(f"  {label:9} {h}: days {x['days']} entries {x['entries']} t {x['t']:+.2f} excess t {x['t_excess']:+.2f}"
                          f" cagr {x['cagr']:+.1%} (equal-weight {x['bench_cagr']:+.1%})")
                else:
                    print(f"  {label:9} {h}: trades {x['trades']} mean {x['mean']:+.3%} t {x['t']:+.2f} daily t {x['daily_t']:+.2f}"
                          f" win {x['win']:.0%}")
        if log:
            def fmt(r):
                return "; ".join(f"{h} t={r[h]['t']:+.2f}" + (f" excess t={r[h]['t_excess']:+.2f} entries={r[h]['entries']}"
                                 if kind == "panel" else f" daily t={r[h]['daily_t']:+.2f} trades={r[h]['trades']} mean={r[h]['mean']:+.3%}")
                                 for h in HALVES)
            T.add(f"{name} (web research test, fixed settings, practice)", area="new ideas", by="claude for greg",
                  verdict="PASS" if ok else "REJECT",
                  notes=f"backtests/web_tests_2026_12_28.py; zero cost (the rule): {fmt(gross)} | 0.1%/side (info): {fmt(net)}; bar {bar:.2f}")
        print()


if __name__ == "__main__":
    main(log="--log" in sys.argv)
