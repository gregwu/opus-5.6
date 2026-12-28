"""Step 1: equal-weight admitted benchmark per half (CAGR, daily t, admitted count at half start/end).
Filter: date < 2026-11-01 (exam lock). No cost in testing (greg, 2026-12-28)."""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
import numpy as np
import pandas as pd
from backtests.sweep import members, panel
from backtests.run import tstat

EXAM = "2026-11-01"

def load():
    df = pd.read_csv("data/sp500_daily.csv", parse_dates=["date"])
    df = df[df["date"] < EXAM]          # exam lock: never read later rows
    p = panel(df, members())
    return p

def bench(p, a, b):
    """Equal-weight admitted book, daily rebalanced: return = mean of admitted stocks' daily returns."""
    c = p["close"]
    ret = c.pct_change(fill_method=None).fillna(0.0)
    adm = p["admitted"]
    ew = ret.where(adm).mean(axis=1)
    m = (c.index >= a) & (c.index <= b)
    r = ew[m]
    nav = (1 + r).cumprod()
    yrs = (c.index[m][-1] - c.index[m][0]).days / 365.25
    cagr = nav.iloc[-1] ** (1 / yrs) - 1
    t = tstat(r)
    n_start = int(adm.loc[c.index[m][0]].sum())
    n_end = int(adm.loc[c.index[m][-1]].sum())
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    return dict(period=f"{a.date()}..{b.date()}", days=len(r), cagr=round(cagr * 100, 2),
                daily_t=round(t, 2), admitted_start=n_start, admitted_end=n_end,
                mean_daily_ret_bp=round(r.mean() * 1e4, 2))

if __name__ == "__main__":
    p = load()
    rows = [bench(p, "1999-01-04", "2012-12-31"), bench(p, "2013-01-01", "2026-10-31")]
    print(pd.DataFrame(rows).to_string(index=False))