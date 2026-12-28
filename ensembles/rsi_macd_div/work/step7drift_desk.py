"""step7drift_desk.py (turn 12): the BRIEF's step 7 - IS IT TIMING OR JUST BEING LONG?

Same run as step 1 (double_rsi 14/50 %B ladder, desk scorer backtests/quick.py), same trades.
Per ticker and per half (H1 2024-04-01..2025-06-30, H2 2025-07-01..2026-10-31):
  a) buy-and-hold: first regular-session open to last close of the half;
  b) fraction of REGULAR-SESSION minutes the rule is long;
  c) the rule's summed net return per trade vs (a) x (b) = the drift it would earn by being
     long that fraction at random.
If the rule's sum does not beat (c), its profit is market drift, not timing.
NOTE: turn 8's memory line 'step 7 done' was the sp500 PANEL grid (turn 6's question), not this step.
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
print("tickers:", len(data))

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


tr = Q.trades(data, double_rsi)
tr["entry_at"] = pd.to_datetime(tr["entry_at"])
print("total trades (all):", len(tr), "mean net %+.3f%%" % (100 * tr["net"].mean()))

rows = []
for sym, d in sorted(data.items()):
    r = Q.rth(d)
    pos = double_rsi(d)
    sub = tr[tr["symbol"] == sym]
    for h, (a, b) in Q.HALVES.items():
        a, b = pd.Timestamp(a), pd.Timestamp(b) + pd.Timedelta(days=1)
        w = (r.index >= a) & (r.index < b)
        rw = r[w]
        posw = pos.reindex(rw.index).fillna(0.0)
        frac = float((posw > 0).mean()) if len(rw) else float("nan")
        bh = float(rw["close"].iloc[-1] / rw["open"].iloc[0] - 1) if len(rw) else float("nan")
        m = (sub["entry_at"] >= a) & (sub["entry_at"] < b)
        t = sub[m]
        rows.append({"sym": sym, "half": h[-1], "n": len(t), "sum_net": t["net"].sum(),
                     "mean_net": t["net"].mean() if len(t) else float("nan"),
                     "frac_long": frac, "bh": bh, "drift": frac * bh})

tab = pd.DataFrame(rows)
pd.set_option("display.width", 200)
for h in ("1", "2"):
    x = tab[tab["half"] == h].copy()
    x["bh%"] = 100 * x["bh"]
    x["drift%"] = 100 * x["drift"]
    x["sum%"] = 100 * x["sum_net"]
    x["excess%"] = x["sum%"] - x["drift%"]
    print(f"\n== half {h} ==")
    print(x[["sym", "n", "sum%", "frac_long", "bh%", "drift%", "excess%"]].to_string(
        index=False, float_format=lambda v: f"{v:+.2f}"))
    tot = x[["n", "sum%"]].sum()
    print(f"ALL: trades {int(tot['n'])}, summed net {tot['sum%']:+.2f}%, "
          f"summed drift {100 * x['drift'].sum():+.2f}%, excess {tot['sum%'] - 100 * x['drift'].sum():+.2f}pp")
    print(f"equal-weight basket buy&hold (mean of 20 tickers): {100 * x['bh'].mean():+.2f}%; "
          f"mean frac long {x['frac_long'].mean():.3f}")

# per-day t of the rule's net returns is already in step1; here add the honest basket view:
# one return per day = mean net of all trades entered that day (desk's daily t), vs the same for drift-matched.
print("\nsanity: step-1 numbers (all/h1/h2 trades, mean net, t, daily t):")
s = Q.score(data, double_rsi)
Q.report(s, "double_rsi 14/50 ladder (step 1 rerun)")
