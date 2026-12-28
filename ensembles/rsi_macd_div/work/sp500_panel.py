"""sp500_panel.py (turn 6): does ANY causal mechanism on data/sp500_daily.csv (the 502-ticker S&P 500
daily panel, a basket -> honest t = one mean return per DAY) reach the desk bar? NOT a parameter tweak of
a rejected family: different dataset, different question. 12 settings, grid fixed before running.
Entry at day t's open on signals from day t-1 and earlier (no peeking); hold K days; 0.1%/side."""
import sys
sys.path.insert(0, ".")
import numpy as np
import pandas as pd

df = pd.read_csv("data/sp500_daily.csv", parse_dates=["date"])
df = df.sort_values(["ticker", "date"]).reset_index(drop=True)
g = df.groupby("ticker")

# causal daily indicators per ticker (all use only bars up to and including day t)
df["rsi2"] = g.close.apply(lambda s: s.rolling(3).apply(
    lambda x: 100.0 if x[-1] >= x[-2] else 0.0, raw=True)).groupby(df.ticker).shift(0)
# proper Wilder-free simple RSI(2): gains/losses of last 2 closes
def rsi2(s):
    d = s.diff()
    up = d.clip(lower=0).ewm(alpha=1/2, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1/2, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return 100 - 100 / (1 + rs)
df["rsi2"] = g.close.transform(rsi2)
df["sma200"] = g.close.transform(lambda s: s.rolling(200).mean())
df["mid"] = g.close.transform(lambda s: s.rolling(20).mean())
df["sd"] = g.close.transform(lambda s: s.rolling(20).std())
df["lo_bb"] = df.mid - 2 * df.sd
df["hi_bb"] = df.mid + 2 * df.sd
df["macd_x_up"] = (df.macd > df.macd_sig) & (df.macd.shift(1) <= df.macd_sig.shift(1))
df["macd_x_up_neg"] = df.macd_x_up & (df.macd_sig < 0)
df["gap_down"] = (df.open.shift(1) < df.close.shift(2)) & (df.close.shift(1) < df.open.shift(1))
df["rsi2_lt10"] = df.rsi2.shift(1) < 10
df["rsi2_lt20"] = df.rsi2.shift(1) < 20
df["bb_lo"] = df.close.shift(1) < df.lo_bb.shift(1)
df["sma_up"] = df.close.shift(1) > df.sma200.shift(1)
df["macd_up"] = df.macd_x_up.shift(1)
df["macd_up_neg"] = df.macd_x_up_neg.shift(1)
df["gapd"] = df.gap_down.shift(1)

COST = 0.002  # 0.1% per side
HALVES = {"H1": ("2024-04-01", "2025-06-30"), "H2": ("2025-07-01", "2026-10-31")}

def run(flagcol, K, label):
    """Buy at day t's open when flag (computed on t-1 and earlier) is True; exit at open of day t+K."""
    ent = df[df[flagcol]].copy()
    if ent.empty:
        print(f"{label:38s} n=0"); return
    ent["exit_price"] = ent.groupby("ticker")["open"].shift(-K)
    ent["hold"] = K
    ent = ent.dropna(subset=["exit_price"])
    ret = ent.exit_price / ent.open - 1 - COST
    ent["ret"] = ret
    out = [f"{label:38s}"]
    for h, (a, b) in [("all", ("1900-01-01", "2099-01-01")), *HALVES.items()]:
        m = (ent.date >= pd.Timestamp(a)) & (ent.date <= pd.Timestamp(b))
        x = ent[m]
        if len(x) < 5:
            out.append(f"{h} n={len(x)}"); continue
        daily = x.groupby(x.date.dt.date)["ret"].mean()
        t_day = daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily))) if len(daily) > 1 else 0.0
        t_tr = x.ret.mean() / (x.ret.std(ddof=1) / np.sqrt(len(x))) if len(x) > 1 else 0.0
        out.append(f"{h} n={len(x)} days={len(daily)} mean {x.ret.mean()*100:+.3f}% "
                   f"t_tr {t_tr:+.2f} daily t {t_day:+.2f} win {(x.ret>0).mean():.0%}")
    print(" | ".join(out))
    sys.stdout.flush()

SETTINGS = [
    ("rsi2_lt10", 5, "A rsi2<10 K5"),
    ("rsi2_lt20", 5, "B rsi2<20 K5"),
    ("bb_lo", 5, "C close<loBB(20,2) K5"),
    ("gapd", 5, "G gap-down-day K5"),
    ("macd_up", 5, "E macd x-up K5"),
    ("macd_up_neg", 5, "F macd x-up sig<0 K5"),
]
for f, k, lab in SETTINGS:
    run(f, k, lab)
# combos
df["combo_D"] = df.sma_up & df.bb_lo
df["combo_H"] = df.sma_up & df.rsi2_lt10
run("combo_D", 5, "D trend+loBB K5")
run("combo_H", 5, "H trend+rsi2<10 K5")
for f, k, lab in [("rsi2_lt10", 10, "I rsi2<10 K10"), ("bb_lo", 10, "J loBB K10"),
                  ("macd_up", 10, "K macd x-up K10"), ("combo_D", 10, "D2 trend+loBB K10")]:
    run(f, k, lab)

from backtests.run import luck_bar
print("luck bar for 12 settings:", round(luck_bar(12), 2), "| desk bar today: t >", max(3.0, luck_bar(12)))
