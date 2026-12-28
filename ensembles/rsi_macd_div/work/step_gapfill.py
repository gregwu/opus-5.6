"""step_gapfill.py (turn 14): the two BRIEF-NAMED mechanisms never scored on the desk scorer.
Grid FIXED before running (5 settings, all within the brief's two families):
  A. double_rsi 14/50 ladder with sell_rule='below' (rustish's second sell rule; step 3 only
     tested 'below' on the MACD form, never on the RSI ladder). 1 setting.
  B. div_cross (the brief's rsi_div_cross / MACD form): bullish divergence (Q.bull_div, confirm bar)
     within the last 5 tf bars (N=5 fixed before looking) AND an entry cross, exit on the reverse cross.
     tf in (60, 240) x trigger in (rsi14 cross over 50, macd line cross over signal with signal<0). 4 settings.
This is NOT re-tuning: both are mechanisms the brief defines and the desk scorer never measured.
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}


def _level(d):
    r = Q.rth(d)
    pb = Q.back(Q.pctb(Q.on(r, "D").close), d)
    return pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)


def double_rsi_below(d, fast=14, slow=50):
    """RSI ladder, sell on ANY close of the sell tf with fast under slow (rustish variant 'below')."""
    r = Q.rth(d)
    level = _level(d)
    buy = pd.Series(False, index=d.index)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        a, b = Q.rsi(c, fast), Q.rsi(c, slow)
        buy |= Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        sell |= Q.back(a < b, d).astype(bool) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, sell)


def div_cross(d, tf=60, trigger="rsi", n=5):
    """Divergence confirmed within the last n tf bars AND entry cross on that tf; exit on reverse cross."""
    b = Q.on(Q.rth(d), tf)
    div = Q.bull_div(b.low, Q.rsi(b.close, 14) if trigger == "rsi" else Q.macd(b.close, 12, 26, 9)[0])
    recent = div.rolling(int(n), min_periods=1).max().astype(bool)
    if trigger == "rsi":
        r = Q.rsi(b.close, 14)
        entry, exit_ = Q.cross_up(r, pd.Series(50.0, index=r.index)), Q.cross_down(r, pd.Series(50.0, index=r.index))
    else:
        line, sig = Q.macd(b.close, 12, 26, 9)
        entry = Q.cross_up(line, sig) & (sig < 0)
        exit_ = Q.cross_down(line, sig)
    return Q.back(Q.position(recent & entry, exit_), d)


SETTINGS = [
    ("double_rsi 14/50 ladder sell=below", double_rsi_below, {}),
    ("div_cross tf=60 rsi", div_cross, dict(tf=60, trigger="rsi")),
    ("div_cross tf=240 rsi", div_cross, dict(tf=240, trigger="rsi")),
    ("div_cross tf=60 macd(sig<0)", div_cross, dict(tf=60, trigger="macd")),
    ("div_cross tf=240 macd(sig<0)", div_cross, dict(tf=240, trigger="macd")),
]
for label, rule, kw in SETTINGS:
    s = Q.score(data, rule, **kw)
    Q.report(s, label)
    sys.stdout.flush()