"""Step 2: 52-week-high quintiles. Feature = close / rolling 252-day max close (incl today).
Rank admitted stocks at each month end, hold one month. Excess = quintile mean monthly return minus
equal-weight admitted monthly return, same window. t on monthly observations (independent), per half.
Filter: date < 2026-11-01 (exam lock). No cost (greg, 2026-12-28)."""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import numpy as np
import pandas as pd
from backtests.sweep import members, panel
from backtests.run import tstat

EXAM = "2026-11-01"

def load():
    df = pd.read_csv("data/sp500_daily.csv", parse_dates=["date"])
    df = df[df["date"] < EXAM]
    return panel(df, members())

def month_ends(idx):
    s = idx.to_series()
    return idx[(s.groupby(s.dt.to_period("M")).transform("max") == idx)]

def run(p, a, b):
    c = p["close"]
    hi252 = c.rolling(252, min_periods=252).max()
    feat = (c / hi252).where(p["admitted"])
    me = [d for d in month_ends(c.index) if pd.Timestamp(a) <= d <= pd.Timestamp(b)]
    rows = []
    for i in range(len(me) - 1):
        d0, d1 = me[i], me[i + 1]
        f = feat.loc[d0].dropna()
        if len(f) < 50:
            continue
        r = (c.loc[d1] / c.loc[d0] - 1).where(p["admitted"].loc[d1] & c.loc[d0].notna()).dropna()
        if len(r) < 50:
            continue
        common = f.index.intersection(r.index)
        q = pd.qcut(f[common].rank(method="first"), 5, labels=[1, 2, 3, 4, 5])
        ew = r[common].mean()
        for k in range(1, 6):
            sel = common[q.values == k]
            rows.append({"half": "H1" if d0.year <= 2012 else "H2", "q": k, "month": d0,
                         "excess_bp": (r[sel].mean() - ew) * 1e4})
    t = pd.DataFrame(rows)
    out = []
    for h in ("H1", "H2"):
        th = t[t.half == h]
        for k in range(1, 6):
            g = th[th.q == k]["excess_bp"]
            out.append({"half": h, "q": k, "mean_bp": round(g.mean(), 1), "t": round(tstat(g), 2),
                        "months": len(g)})
    return pd.DataFrame(out)

if __name__ == "__main__":
    p = load()
    tbl = run(p, "1999-01-04", "2026-10-31")
    print(tbl.to_string(index=False))
    mono = tbl.pivot(index="q", columns="half", values="mean_bp")
    print("\nmonotonic H1:", bool((mono.H1.diff().dropna() > 0).all() or (mono.H1.diff().dropna() < 0).all()))
    print("monotonic H2:", bool((mono.H2.diff().dropna() > 0).all() or (mono.H2.diff().dropna() < 0).all()))
