"""step6b_1h.py (turn 5): completion of step 4's 1h arm under the honest reading.
Turn 3's step-4 semantics (filter the buys whose tf == buy_tf) makes a 1h filter VACUOUS on the
%B ladder, because the ladder buys only on 30m (L0,L1) and 240m (L2-L4) -- verified in step6_combos.py
(run A: identical 603/790 trades). The brief says step 4 covers 30m/1h/4h, so the non-vacuous 1h reading
is: gate ALL ladder buys (any tf) with a bullish divergence confirmed within the last N=5 CLOSED 60m
bars. Grid fixed before running (2 settings): rule_kind rsi, div {rsi, macd} on the 60m chart.
Question: does the mean net rise in BOTH halves vs the unfiltered baseline (H1 +0.613%, H2 +1.185%)?
Does anything clear the pass bar?
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}
N = 5


def _level(d):
    r = Q.rth(d)
    pb = Q.back(Q.pctb(Q.on(r, "D").close), d)
    return pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)


def _div_recent(d, tf, ind, n=N):
    b = Q.on(Q.rth(d), tf)
    ev = Q.bull_div(b.low, ind(b.close)).astype(float)
    recent = ev.rolling(n, min_periods=1).max() > 0
    return (ev.astype(bool) | recent).reindex(ev.index.union(d.index)).fillna(False).reindex(d.index)


IND = {"rsi": lambda c: Q.rsi(c, 14), "macd": lambda c: Q.macd(c, 12, 26, 9)[0]}


def rule_1h_gate(div_name):
    def f(d):
        r = Q.rth(d)
        level = _level(d)
        div = _div_recent(d, 60, IND[div_name])
        buy = pd.Series(False, index=d.index)
        for tf in (30, 60, 120, 240):
            c = Q.on(r, tf).close
            a, b = Q.rsi(c, 14), Q.rsi(c, 50)
            e = Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
            buy |= e & div
        sell = pd.Series(False, index=d.index)
        for tf in (30, 60, 120, 240):
            c = Q.on(r, tf).close
            a, b = Q.rsi(c, 14), Q.rsi(c, 50)
            sell |= Q.at(Q.cross_down(a, b), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
        return Q.position(buy, sell)
    return f


for div_name in ("rsi", "macd"):
    s = Q.score(data, rule_1h_gate(div_name))
    Q.report(s, f"1h-chart divergence gates ALL buys, div={div_name}")
    print("  clears bar:", Q.passes(s))
    sys.stdout.flush()