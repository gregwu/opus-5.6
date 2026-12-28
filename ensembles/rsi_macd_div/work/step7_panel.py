"""step7_panel.py (turn 6/7): does ANY mechanism on data/sp500_daily.csv (502-ticker daily panel)
reach the desk's pass bar on the practice halves? Grid fixed in turn 6's note BEFORE running
(A..H with K=5, plus K=10 versions of A/C/E). Causal: signal on day t-1 close, entry day t open,
exit open of day t+K. Cost 0.2% round trip. Daily t (one return per signal day, basket mean) is
the honest t; trade t printed but not used to judge.
"""
import sys
sys.path.insert(0, ".")
import math
import numpy as np
import pandas as pd

COST = 0.002  # 0.2% round trip
H1 = ("2024-04-01", "2025-06-30")
H2 = ("2025-07-01", "2026-10-31")


def load_panel():
    df = pd.read_csv("data/sp500_daily.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df[(df["date"] >= "2023-06-01") & (df["date"] <= "2026-10-31")]  # warmup for SMA200
    px = df.pivot(index="date", columns="ticker", values="close").sort_index()
    op = df.pivot(index="date", columns="ticker", values="open").sort_index()
    lo = df.pivot(index="date", columns="ticker", values="low").sort_index()
    return px, op, lo


def ema_w(x, n):
    return x.ewm(span=n, adjust=False).mean()


def rsi_w(x, n=14):
    d = x.diff().fillna(0.0)
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn.replace(0, 1e-12))


def signals(px, op, lo, name, K):
    """Boolean frame (date x ticker): True = enter at this day's open."""
    r2 = rsi_w(px, 2)
    sma200 = px.rolling(200).mean()
    m, sd = px.rolling(20).mean(), px.rolling(20).std(ddof=0)
    lower = m - 2 * sd
    line, sig = (ema_w(px, 12) - ema_w(px, 26)), ema_w(ema_w(px, 12) - ema_w(px, 26), 9)
    if name == "rsi2_10":
        s = r2 < 10
    elif name == "rsi2_20":
        s = r2 < 20
    elif name == "bb":
        s = px < lower
    elif name == "trend_pullback":
        s = (px > sma200) & (px < lower)
    elif name == "macd_cross":
        s = (line > sig) & (line.shift(1) <= sig.shift(1))
    elif name == "macd_cross_below0":
        s = (line > sig) & (line.shift(1) <= sig.shift(1)) & (sig < 0)
    elif name == "gap_down":
        s = (op.shift(1) < px.shift(2)) & (px.shift(1) < op.shift(1))
    elif name == "trend_oversold":
        s = (px > sma200) & (r2 < 10)
    else:
        raise ValueError(name)
    return s.fillna(False)


def score_rule(px, op, name, K):
    sig = signals(px, op, None, name, K)
    # shift the signal one day: act on day t's open
    s = sig.shift(1).fillna(False)
    # FIX (turn 8): the original loop iterated over EVERY True (date, ticker) cell and kept only the
    # first per date, then averaged ALL tickers' returns that day -- measuring "buy everything every
    # day", identical for every rule. Score the SIGNAL properly: on each day, the mean net return of
    # only the tickers that signalled that day (one observation per signal day = the desk's daily t).
    S = s.values
    rows = []
    for i in range(len(px.index)):
        if i + K >= len(px.index):
            continue  # no exit price: not counted
        d = px.index[i]
        if d < pd.Timestamp(H1[0]) or d > pd.Timestamp(H2[1]):
            continue
        cols = np.where(S[i])[0]
        if len(cols) == 0:
            continue
        e_px = op.iloc[i, cols]
        x_px = op.iloc[i + K, cols]
        mask = ~(e_px.isna() | x_px.isna())
        cols = cols[mask.values]
        if len(cols) == 0:
            continue
        net = op.iloc[i + K, cols].values / op.iloc[i, cols].values - 1 - COST
        rows.append((d, len(cols), float(net.mean())))
    if not rows:
        return None
    out = pd.DataFrame(rows, columns=["date", "n", "mean_net"]).set_index("date")
    # halves
    res = {}
    for hname, (a, b) in (("H1", H1), ("H2", H2)):
        sub = out.loc[(out.index >= a) & (out.index <= b)]
        n_days = len(sub)
        n_tr = int(sub["n"].sum())
        daily = sub["mean_net"]
        t_daily = daily.mean() / daily.std() * math.sqrt(len(daily)) if len(daily) > 2 else float("nan")
        res[hname] = (n_days, n_tr, daily.mean() * 100, t_daily)
    return res, out


def main():
    px, op, lo = load_panel()
    print("panel:", px.shape, px.index.min().date(), px.index.max().date(), file=sys.stderr)
    grid = [("rsi2_10", 5), ("rsi2_20", 5), ("bb", 5), ("trend_pullback", 5), ("macd_cross", 5),
            ("macd_cross_below0", 5), ("gap_down", 5), ("trend_oversold", 5),
            ("rsi2_10", 10), ("bb", 10), ("macd_cross", 10)]
    ranked = []
    for name, K in grid:
        r = score_rule(px, op, name, K)
        if r is None:
            print(f"{name} K={K}: no trades")
            continue
        res, out = r
        h1, h2 = res["H1"], res["H2"]
        print(f"{name:22s} K={K:2d} | H1 days {h1[0]:4d} tr {h1[1]:6d} mean {h1[2]:+.3f}% "
              f"daily t {h1[3]:+.2f} | H2 days {h2[0]:4d} tr {h2[1]:6d} mean {h2[2]:+.3f}% "
              f"daily t {h2[3]:+.2f}")
        ranked.append((h1[3], name, K, h2[3]))
    print("\nRanked by HALF 1 daily t only:")
    for t1, name, K, t2 in sorted(ranked, reverse=True):
        print(f"  {name:22s} K={K:2d} H1 daily t {t1:+.2f} -> H2 daily t {t2:+.2f}")


if __name__ == "__main__":
    main()