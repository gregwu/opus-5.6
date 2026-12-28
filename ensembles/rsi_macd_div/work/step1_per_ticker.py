"""step1_per_ticker.py (turn 39): step 1 of the brief, per-ticker table.
double_rsi 14/50 with the default %B ladder (buy_tf/sell_tf 30,30,240,240,240 / 240,240,120,60,30),
regular-hours bars from the 1m data, scored by backtests/quick.py exactly like the desk scores a card.
Prints: overall + per-half summary, then per ticker: trades / mean net / trade t in each half,
plus the SOXL subset as the check against trial 37 (SOXL 30m bars: 252 trades, t 1.40)."""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
print("tickers:", len(data), "rows:", sum(len(d) for d in data.values()))

LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}


def _level(d):
    r = Q.rth(d)
    pb = Q.back(Q.pctb(Q.on(r, "D").close), d)
    return pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)


def double_rsi(d, fast=14, slow=50):
    r = Q.rth(d)
    level = _level(d)
    buy = pd.Series(False, index=d.index)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        a, b = Q.rsi(c, fast), Q.rsi(c, slow)
        buy |= Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        sell |= Q.at(Q.cross_down(a, b), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, sell)


s = Q.score(data, double_rsi)
Q.report(s, "double_rsi 14/50 default ladder")
tr = s["trades"]
print("-- per ticker (all / H1 / H2): trades, mean net %, trade t --")
for sym in sorted(data):
    sub = tr[tr["symbol"] == sym]
    row = []
    for h in ("all", "half 1", "half 2"):
        a, b = Q.HALVES[h] if h != "all" else ("1900-01-01", "2026-12-31")
        m = (sub["entry_at"] >= pd.Timestamp(a)) & (sub["entry_at"] < pd.Timestamp(b) + pd.Timedelta(days=1))
        x = Q.stats(sub[m])
        row.append(f"{x['trades']:4d} {x['mean_net']*100:+6.2f}% t{x['t']:+5.2f}")
    print(f"  {sym:5s} all {row[0]} | H1 {row[1]} | H2 {row[2]}")
    sys.stdout.flush()

soxl = tr[tr["symbol"] == "SOXL"]
print(f"-- SOXL subset of the ladder: {len(soxl)} trades (trial 37 was a SOXL 30m-only rule: 252 trades, t 1.40, "
      f"bar 3.00 -- different settings, not the same rule)")
print(f"   SOXL ladder all: {Q.stats(soxl)}")