"""step4_desk.py (turn 3): divergence as an ENTRY FILTER on the desk scorer. N=5 fixed before looking.
For each buy event (cross on its buy tf, at the %B level), keep it only if a bullish RSI14 or MACD-line
divergence (Q.bull_div, confirm-bar semantics) was confirmed within the last N CLOSED bars of that buy
tf. Compared against the unfiltered rule on the same bars. Grid: {double_rsi, macd12} x {rsi, macd} x
{buy_tf 30, 240} = 8 filtered runs + 2 unfiltered baselines.
"""
import sys
sys.path.insert(0, ".")
import numpy as np
import pandas as pd
import backtests.quick as Q

data = Q.load()
LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}
N = 5  # fixed before looking


def _level(d):
    r = Q.rth(d)
    pb = Q.back(Q.pctb(Q.on(r, "D").close), d)
    return pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)


def _div_recent(d, tf, ind, n=N):
    """True on 1m bars where a divergence was confirmed within the last n CLOSED tf bars (event bars kept)."""
    b = Q.on(Q.rth(d), tf)
    ev = Q.bull_div(b.low, ind(b.close)).astype(float)
    recent = ev.rolling(n, min_periods=1).max() > 0          # true on bars with a recent confirm
    return (ev.astype(bool) | recent).reindex(ev.index.union(d.index)).fillna(False).reindex(d.index)


def macd_line(c):
    return Q.macd(c, 12, 26, 9)[0]


def filtered(rule_kind, ind, buy_tf, sell_rule="cross"):
    def f(d):
        r = Q.rth(d)
        level = _level(d)
        want = [k for k, v in LADDER.items() if v[0] == buy_tf]
        div = _div_recent(d, buy_tf, ind)
        buys = []
        for tf in (30, 60, 120, 240):
            c = Q.on(r, tf).close
            if rule_kind == "rsi":
                a, b = Q.rsi(c, 14), Q.rsi(c, 50)
            else:
                a, b = Q.macd(c, 12, 26, 9)
            e = Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
            buys.append(e)
        buy = pd.concat(buys, axis=0).reindex(d.index).fillna(False)
        if buy_tf in (30, 240):
            # keep only buys on the wanted tf whose level is in `want` AND a recent divergence
            keep = pd.Series(False, index=d.index)
            for tf in (30, 60, 120, 240):
                if v0 != tf:
                    continue
            buy = buy & div & level.isin(want)
        # sell: cross on the sell tf per level (same as unfiltered)
        sell = pd.Series(False, index=d.index)
        for tf in (30, 60, 120, 240):
            c = Q.on(r, tf).close
            if rule_kind == "rsi":
                a, b = Q.rsi(c, 14), Q.rsi(c, 50)
            else:
                a, b = Q.macd(c, 12, 26, 9)
            if sell_rule == "cross":
                sell |= Q.at(Q.cross_down(a, b), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
            else:
                sell |= Q.back(a <= b, d).astype(bool) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
        return Q.position(buy, sell)
    return f


# simpler: build per-tf buy events with the level mask, then filter by divergence recency on that tf
def rule2(rule_kind, ind, buy_tf, div_on):
    def f(d):
        r = Q.rth(d)
        level = _level(d)
        buy = pd.Series(False, index=d.index)
        for tf in (30, 60, 120, 240):
            c = Q.on(r, tf).close
            if rule_kind == "rsi":
                a, b = Q.rsi(c, 14), Q.rsi(c, 50)
            else:
                a, b = Q.macd(c, 12, 26, 9)
            e = Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
            if tf == buy_tf and div_on is not None:
                e = e & _div_recent(d, tf, div_on)
            buy |= e
        sell = pd.Series(False, index=d.index)
        for tf in (30, 60, 120, 240):
            c = Q.on(r, tf).close
            if rule_kind == "rsi":
                a, b = Q.rsi(c, 14), Q.rsi(c, 50)
            else:
                a, b = Q.macd(c, 12, 26, 9)
            sell |= Q.at(Q.cross_down(a, b), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
        return Q.position(buy, sell)
    return f


IND = {"rsi": lambda c: Q.rsi(c, 14), "macd": macd_line}
for kind in ("rsi", "macd"):
    for buy_tf in (30, 240):
        for div_name in ("rsi", "macd"):
            s = Q.score(data, rule2(kind, None, buy_tf, IND[div_name]))
            Q.report(s, f"{kind} buy_tf={buy_tf} div={div_name} N={N}")
            sys.stdout.flush()
# unfiltered baselines
Q.report(Q.score(data, rule2("rsi", None, None, None)), "baseline double_rsi ladder (no div filter)")
Q.report(Q.score(data, rule2("macd", None, None, None)), "baseline macd12 ladder (no div filter)")