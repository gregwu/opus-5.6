"""step6_combos.py (turn 5): step 6 combination + step 4's missing 1h arm + suspicious-row check.
Grid fixed before running (7 runs, desk scorer backtests/quick.py):
  A. step 4 completion: the brief's step 4 says 30m/1h/4h; turn 3 ran only 30/240. The rustish %B ladder
     buys ONLY on 30m (L0,L1) and 240m (L2-L4) -- no level buys on 60m -- so a 60m divergence filter
     (step4_desk semantics: filter the buys whose tf == buy_tf) is expected VACUOUS = baseline. Verified
     by trade count. rule_kind rsi, div rsi.
  B. step 6 combination (the feature that held in BOTH halves on mean net, board #258): 4h buys +
     recent 4h divergence (N=5). Two definitions:
       B1 step4 semantics: ladder rule, 240m buys need a recent divergence (other-tf buys unfiltered);
          div {rsi, macd}, rule_kind rsi. Re-score + Q.passes.
       B2 clean combination: ALL buys restricted to the 240m levels (L2-L4) AND a recent 240m divergence;
          div {rsi, macd}. + Q.passes.
  C. suspicious row from step 5 (div_alone tf=D ind=macd exit=macd_cross, H2 mean +37.6% on 4 trades,
     board #258 point 3): print the half-2 trades that carry it.
Question per brief/#258: does the filter raise the MEAN NET in BOTH halves? Does any combination clear
the pass bar (t>bar each half, daily t>2, >=100 tr/half)?
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}
N = 5  # fixed before looking (turn 3)


def _level(d):
    r = Q.rth(d)
    pb = Q.back(Q.pctb(Q.on(r, "D").close), d)
    return pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)


def _div_recent(d, tf, ind, n=N):
    """True on 1m bars where a divergence was confirmed within the last n CLOSED tf bars."""
    b = Q.on(Q.rth(d), tf)
    ev = Q.bull_div(b.low, ind(b.close)).astype(float)
    recent = ev.rolling(n, min_periods=1).max() > 0
    return (ev.astype(bool) | recent).reindex(ev.index.union(d.index)).fillna(False).reindex(d.index)


def macd_line(c):
    return Q.macd(c, 12, 26, 9)[0]


IND = {"rsi": lambda c: Q.rsi(c, 14), "macd": macd_line}


def ladder_buy(d, kind, buy_tf=None, div_fn=None, restrict_levels=None):
    r = Q.rth(d)
    level = _level(d)
    buy = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        if kind == "rsi":
            a, b = Q.rsi(c, 14), Q.rsi(c, 50)
        else:
            a, b = Q.macd(c, 12, 26, 9)
        e = Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        if restrict_levels is not None:
            e = e & level.isin(restrict_levels)
        if buy_tf is not None and tf == buy_tf and div_fn is not None:
            e = e & _div_recent(d, tf, div_fn)
        buy |= e
    return buy


def ladder_sell(d, kind):
    r = Q.rth(d)
    level = _level(d)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        if kind == "rsi":
            a, b = Q.rsi(c, 14), Q.rsi(c, 50)
        else:
            a, b = Q.macd(c, 12, 26, 9)
        sell |= Q.at(Q.cross_down(a, b), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return sell


def rule_step4(kind, buy_tf, div_name):
    def f(d):
        dfn = IND[div_name] if buy_tf is not None else None
        buy = ladder_buy(d, kind, buy_tf=buy_tf, div_fn=dfn)
        return Q.position(buy, ladder_sell(d, kind))
    return f


def rule_combo(kind, div_name, restrict):
    def f(d):
        lv = [2, 3, 4] if restrict else None
        buy = ladder_buy(d, kind, buy_tf=240, div_fn=IND[div_name], restrict_levels=lv)
        return Q.position(buy, ladder_sell(d, kind))
    return f


def div_alone(d, tf="D", exit_mode="macd_cross"):
    b = Q.on(Q.rth(d), tf)
    line, sig = Q.macd(b.close, 12, 26, 9)
    ev = Q.bull_div(b.low, line)
    pos = Q.position(ev, Q.cross_down(line, sig))
    return Q.back(pos, d)


# --- A: 1h arm vacuity check -------------------------------------------------
base = Q.score(data, rule_step4("rsi", None, None))
Q.report(base, "baseline double_rsi ladder")
a1 = Q.score(data, rule_step4("rsi", 60, "rsi"))
Q.report(a1, "A buy_tf=60 div=rsi (step4 semantics)")
print("  A vacuity: H1 trades", a1["half 1"]["trades"], "vs baseline", base["half 1"]["trades"],
      "| H2", a1["half 2"]["trades"], "vs", base["half 2"]["trades"])
sys.stdout.flush()

# --- B: step 6 combination ---------------------------------------------------
for div_name in ("rsi", "macd"):
    s = Q.score(data, rule_step4("rsi", 240, div_name))
    Q.report(s, f"B1 combo(step4 semantics) div={div_name}")
    print("  B1 clears bar:", Q.passes(s))
    s2 = Q.score(data, rule_combo("rsi", div_name, restrict=True))
    Q.report(s2, f"B2 combo(restrict L2-L4) div={div_name}")
    print("  B2 clears bar:", Q.passes(s2))
    sys.stdout.flush()

# --- C: suspicious row -------------------------------------------------------
sc = Q.score(data, div_alone)
Q.report(sc, "C div_alone tf=D ind=macd exit=macd_cross")
tr = sc["trades"]
a, b = Q.HALVES["half 2"]
m = (tr["entry_at"] >= pd.Timestamp(a)) & (tr["entry_at"] < pd.Timestamp(b) + pd.Timedelta(days=1))
h2 = tr[m].sort_values("net", ascending=False)
print("  C half-2 trades (n=%d):" % len(h2))
print(h2[["symbol", "entry_at", "exit_at", "gross", "net"]].head(8).to_string(index=False))
sys.stdout.flush()