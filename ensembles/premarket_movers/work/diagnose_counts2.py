"""Step 9+10 (turn 71): SOXL pre-market gap residual vs 3x SOXX gap; score rules A and B once each.

Residual = gap_SOXL - 3 x gap_SOXX at the close of the 09:29 ET bar.
Prior close = close of the 15:59 ET bar of the previous session (last bar starting <= 15:59 ET
if the exact 15:59 bar is missing - thin tickers; skip counted if none).
Rule A (long):  residual <= -1.0% -> buy SOXL at 09:30 ET bar open, sell at 10:30 ET bar open.
Rule B (short): residual >= +1.0% -> short SOXL at 09:30 ET open, cover at 10:30 ET open.
No cost (desk rule 2026-12-28). One step per turn; this script reruns/extends prior work.
"""
import sys
sys.path.insert(0, "/workspace")
import numpy as np
import pandas as pd

SOXX_CSV = "/workspace/data/minute_extra/SOXX_1m.csv"
SOXL_CSV = "/workspace/data/minute_sip/SOXL_1m.csv"
H1 = ("2024-04-01", "2025-06-30")
H2 = ("2025-07-01", "2026-10-31")


def load(path):
    df = pd.read_csv(path, parse_dates=["timestamp"])
    ny = df["timestamp"].dt.tz_localize("UTC").dt.tz_convert("America/New_York")
    df["et_min"] = ny.dt.hour * 60 + ny.dt.minute
    df["date"] = ny.dt.date
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


soxx = load(SOXX_CSV)
soxl = load(SOXL_CSV)

# index helpers: per date, sorted bar starts
def by_date(df):
    return {d: g for d, g in df.groupby("date")}

sd_x = by_date(soxx)
sd_l = by_date(soxl)

all_dates = sorted(set(sd_x) & set(sd_l))

rows = []
skips = {"no_soxx_0900_0929": 0, "no_prior_close_x": 0, "no_prior_close_l": 0,
         "no_soXL_0930": 0, "no_soXL_1030": 0}
for d in all_dates:
    gx = sd_x[d]
    gl = sd_l[d]
    # prior session close for each ticker: last bar with et_min <= 959 (15:59 ET) on an earlier date
    def prior_close(g):
        prev = g[g["et_min"] <= 959]
        if len(prev) == 0:
            return None
        return float(prev.iloc[-1]["close"])
    # need previous session's bar: current date's bars are today; prior close must come from
    # an EARLIER date. Build per-ticker map of date -> last RTH close once, outside loop instead.
    # (placeholder removed; real logic below)
    break

# Efficient: precompute per-date prior close from the FULL history
def prior_close_map(df):
    rth = df[df["et_min"] <= 959]  # bars starting 04:00..15:59 ET
    last = rth.groupby("date").agg(close=("close", "last"), ts=("timestamp", "last"))
    last["prev_close"] = last["close"].shift(1)
    return last["prev_close"]

pc_x = prior_close_map(soxx)
pc_l = prior_close_map(soxl)

# last pre-market trade per date (bar start <= 09:29 ET => et_min <= 569)
def pm_last(df):
    pm = df[df["et_min"] <= 569]
    g = pm.groupby("date").agg(px=("close", "last"), ts=("timestamp", "last"), n=("close", "size"))
    return g

pm_x = pm_last(soxx)
pm_l = pm_last(soxl)

# SOXX must have a trade 09:00..09:29 ET (et_min 540..569)
def has_window(df, lo, hi):
    w = df[(df["et_min"] >= lo) & (df["et_min"] <= hi)]
    return set(w["date"])

soxx_pm_window = has_window(soxx, 540, 569)

# open of 09:30 ET bar and 10:30 ET bar for SOXL
def open_at(df, minute):
    b = df[df["et_min"] == minute]
    return b.set_index("date")["open"]

soxl_0930 = open_at(soxl, 570)
soxl_1030 = open_at(soxl, 630)

recs = []
for d in all_dates:
    if d not in soxx_pm_window:
        skips["no_soxx_0900_0929"] += 1
        continue
    pxc = pc_x.get(d)
    plc = pc_l.get(d)
    if pxc is None or (isinstance(pxc, float) and np.isnan(pxc)):
        skips["no_prior_close_x"] += 1
        continue
    if plc is None or (isinstance(plc, float) and np.isnan(plc)):
        skips["no_prior_close_l"] += 1
        continue
    x = pm_x.loc[d] if d in pm_x.index else None
    l = pm_l.loc[d] if d in pm_l.index else None
    if x is None or l is None:
        skips["no_soxx_0900_0929"] += 1
        continue
    gap_x = float(x["px"]) / float(pxc) - 1.0
    gap_l = float(l["px"]) / float(plc) - 1.0
    res = gap_l - 3.0 * gap_x
    e = soxl_0930.get(d)
    xit = soxl_1030.get(d)
    if e is None:
        skips["no_soXL_0930"] += 1
        continue
    if xit is None:
        skips["no_soXL_1030"] += 1
        continue
    ret = float(xit) / float(e) - 1.0
    ref = pd.Timestamp(d).normalize() + pd.Timedelta(hours=9, minutes=30)  # 09:30 ET wall clock
    age_x = (ref - x["ts"].tz_localize(None)).total_seconds() / 60.0  # rough age vs 09:30
    age_l = (ref - l["ts"].tz_localize(None)).total_seconds() / 60.0
    recs.append(dict(date=d, gap_x=gap_x, gap_l=gap_l, res=res, ret=ret,
                     age_x=age_x, age_l=age_l))

r = pd.DataFrame(recs)
r["half"] = np.where(r["date"] <= pd.Timestamp(H1[1]).date(), "H1",
                     np.where(r["date"] >= pd.Timestamp(H2[0]).date(), "H2", "mid"))
r = r[r["half"].isin(["H1", "H2"])].copy()
r = r[r["date"] >= pd.Timestamp("2024-04-01").date()].copy()  # practice period starts 2024-04-01

print("skips:", skips)
print("usable days:", len(r), " H1:", int((r.half == "H1").sum()), " H2:", int((r.half == "H2").sum()))
print("last-trade age > 5 min apart, share of usable days:",
      round(float(((r.age_x - r.age_l).abs() > 5.0).mean()), 3),
      " (mean |ageX-ageL| =", round(float((r.age_x - r.age_l).abs().mean()), 1), "min)")

for h in ["H1", "H2"]:
    s = r[r.half == h]
    q = s["res"].quantile([0.05, 0.5, 0.95])
    print(f"{h} residual: n={len(s)} mean={s['res'].mean()*100:.3f}% "
          f"p5={q[0.05]*100:.2f}% p50={q[0.5]*100:.2f}% p95={q[0.95]*100:.2f}%")

def score(df, side, label):
    for h in ["H1", "H2"]:
        s = df[df.half == h]
        if side == "long":
            tr = s[s["res"] <= -0.01]
            rets = tr["ret"]
        else:
            tr = s[s["res"] >= 0.01]
            rets = -tr["ret"]
        n = len(rets)
        if n == 0:
            print(f"{label} {h}: 0 trades")
            continue
        mu = float(rets.mean())
        sd = float(rets.std(ddof=1)) if n > 1 else float("nan")
        t = mu / sd * np.sqrt(n) if sd and sd > 0 else float("nan")
        # daily t: one trade per day here (single ticker SOXL), so daily t == t unless
        # multiple trades same day (impossible: one signal per day)
        daily = rets.groupby(tr["date"]).mean()
        t_daily = float(daily.mean() / daily.std(ddof=1) * np.sqrt(len(daily))) if len(daily) > 1 else float("nan")
        wr = float((rets > 0).mean())
        print(f"{label} {h}: trades={n} mean={mu*100:.3f}% t={t:.2f} daily_t={t_daily:.2f} win={wr:.2f}")

score(r, "long", "A_long")
score(r, "short", "B_short")

# bucket table (step 9 support, for the note)
for h in ["H1", "H2"]:
    s = r[r.half == h]
    bins = [(-9, -0.02), (-0.02, -0.01), (-0.01, 0.01), (0.01, 0.02), (0.02, 9)]
    for lo, hi in bins:
        b = s[(s["res"] > lo) & (s["res"] <= hi)]
        if len(b):
            print(f"{h} res ({lo*100:.0f},{hi*100:.0f}]%: n={len(b)} mean_ret={b['ret'].mean()*100:.3f}%")