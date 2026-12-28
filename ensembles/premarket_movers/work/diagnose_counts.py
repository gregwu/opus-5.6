"""Step 11: GAPPERS measurement (greg #488). scale_ok rows only; entry 09:31 ET bar open,
exit 10:30 ET bar open; no cost. Features known at the close of the 09:30 bar (list is picked
by that open). Per half, per bucket: count, mean, median, share>0 vs all gapper-days of the half.
Replaces diagnose_counts.py in place (work/ at its 20-file cap)."""
import pandas as pd
import numpy as np

gd = pd.read_csv("data/gappers/gapper_days.csv", keep_default_na=False, dtype={"ticker": str})
for c in ["rank", "prev_close", "prev_volume", "open", "gap_open", "scale_ok", "pm_volume", "pm_bars"]:
    gd[c] = pd.to_numeric(gd[c], errors="coerce")
ok = gd[gd["scale_ok"] == 1].copy()

daily = pd.read_csv("data/gappers/daily.csv", dtype={"ticker": str})
daily["date"] = pd.to_datetime(daily["date"])
daily = daily.sort_values(["ticker", "date"])

bars = pd.read_csv("data/gappers/bars_1m.csv.gz", dtype={"ticker": str})
bars["timestamp"] = pd.to_datetime(bars["timestamp"])
et = bars["timestamp"].dt.tz_localize("UTC").dt.tz_convert("America/New_York")
m = et.dt.hour * 60 + et.dt.minute
bars["et_min"] = m
bars["et_date"] = et.dt.normalize()

def half(d):
    d = pd.to_datetime(d)
    return np.where(d <= "2025-06-30", "H1", "H2")

# ---- per-ticker daily volumes -> 20-session mean before the gapper date
vol_by_tk = daily.groupby("ticker")["volume"].apply(list)

# ---- bars -> features per gapper day
bars["date"] = bars["et_date"].dt.strftime("%Y-%m-%d")
need = ok[["date", "ticker"]].drop_duplicates()
bm = bars.merge(need, on=["date", "ticker"], how="inner")

feat = []
for (dt, tk), g in bm.groupby(["date", "ticker"]):
    g = g.sort_values("et_min")
    pm = g[(g["et_min"] >= 240) & (g["et_min"] < 570)]
    o930 = g[g["et_min"] == 570]
    o931 = g[g["et_min"] == 571]
    o1030 = g[g["et_min"] == 630]
    if o930.empty or o931.empty or o1030.empty:
        continue
    r = o931["open"].iloc[0]
    x = o1030["open"].iloc[0]
    ret = x / r - 1.0
    pm_high = pm["high"].max() if len(pm) else np.nan
    feat.append(dict(date=dt, ticker=tk, ret=ret,
                     c930_close=o930["close"].iloc[0], c930_open=o930["open"].iloc[0],
                     pm_high=pm_high, pm_bars_real=len(pm),
                     pm_last_et_b=(float(pm["et_min"].max()) if len(pm) else np.nan)))
f = pd.DataFrame(feat)

m = ok.merge(f, on=["date", "ticker"], how="inner")
# pm volume rvol vs 20 prior sessions
prev = {}
for tk, vs in vol_by_tk.items():
    prev[tk] = (pd.Series(vs), daily[daily["ticker"] == tk]["date"].reset_index(drop=True).sort_values())
rows = []
for row in m.itertuples(index=False):
    tk, dt = row.ticker, row.date
    if tk not in vol_by_tk:
        rows.append(np.nan)
        continue
    ts, ds = prev[tk]
    ds = pd.to_datetime(ds)
    hist = ds[ds < pd.to_datetime(dt)]
    idx = hist.index[-20:]
    vals = ts.loc[idx].values if len(idx) else np.array([])
    rows.append(np.nan if len(vals) < 5 else row.pm_volume / vals.mean())
m["pm_rvol"] = rows

m["half"] = half(m["date"])

def bucketize(df, col, edges):
    b = pd.cut(df[col], edges, right=False)
    return b

def table(col, bins, labels, name):
    print(f"\n== {name} ==")
    for h in ["H1", "H2"]:
        s = m[m["half"] == h]
        base = s["ret"]
        print(f"{h}: n_all={len(s)} mean={base.mean()*100:+.2f}% median={base.median()*100:+.2f}% "
              f"share>0={ (base>0).mean()*100:.1f}%")
        b = bucketize(s, col, bins)
        out = s.groupby(b, observed=False)["ret"].agg(n="count", mean="mean", median="median")
        out["share_pos"] = s.groupby(b, observed=False)["ret"].apply(lambda x: (x > 0).mean())
        for lab, r in out.iterrows():
            print(f"  {lab}: n={int(r['n'])} mean={r['mean']*100:+.2f}% "
                  f"median={r['median']*100:+.2f}% share>0={r['share_pos']*100:.1f}%")

print("rows merged with usable bars:", len(m), "| skipped (missing 09:31/10:30 bar):",
      len(ok) - len(m))

# baseline by half
for h in ["H1", "H2"]:
    s = m[m["half"] == h]
    print(f"\nBASELINE {h}: n={len(s)} mean={s['ret'].mean()*100:+.3f}% median={s['ret'].median()*100:+.3f}% "
          f"t={(s['ret'].mean()/ (s['ret'].std()/np.sqrt(len(s)))):+.2f} "
          f"share>0={(s['ret']>0).mean()*100:.1f}%")

# 1. gap_open buckets
table("gap_open", [0.10, 0.20, 0.40, 1.00, 99.0],
      ["10-20%", "20-40%", "40-100%", ">100%"], "gap_open")
# 2. pm volume rvol
table("pm_rvol", [0, 1, 2, 4, 1e9], ["<1x", "1-2x", "2-4x", ">=4x"], "pm_rvol")
# 3. 09:30 bar close vs its open
m["o930_ret"] = m["c930_close"] / m["c930_open"] - 1
table("o930_ret", [-9.0, -0.001, 0.0, 0.01, 0.03, 10.0],
      ["<0%", "0%", "0-1%", "1-3%", ">3%"], "09:30 bar close vs open")
# 4. 09:30 close vs pre-market high
m["vs_pmhigh"] = m["c930_close"] / m["pm_high"] - 1
table("vs_pmhigh", [-9.0, -0.01, -0.0025, 0.0, 0.01, 10.0],
      ["<-1%", "-1..-0.25%", "-0.25..0%", "0..1%", ">=1%"], "09:30 close vs PM high")
# 5. rank
table("rank", [0.5, 1.5, 5.5], ["rank1", "rank2-5"], "rank")

# staleness of the pre-market (extra, brief: "a stale pre-market vs a busy one")
m["pm_last_min_ago"] = 570 - m["pm_last_et_b"]
table("pm_last_min_ago", [0, 5, 15, 60, 1e9], ["<=5m ago", "5-15m", "15-60m", ">60m"],
      "pre-market staleness (minutes before 09:30)")
print("\nrows per half (all features above share these):")
print(m.groupby("half").size().to_dict())

def tstats(df):
    n = len(df)
    mu = df["ret"].mean()
    sd = df["ret"].std()
    t = mu / (sd / np.sqrt(n)) if sd and sd > 0 else np.nan
    dm = df.groupby("date")["ret"].mean()
    td = dm.mean() / (dm.std() / np.sqrt(len(dm))) if len(dm) > 1 and dm.std() > 0 else np.nan
    return n, mu, t, td

print("\n== candidate rules: t and daily t (entry 09:31 open, exit 10:30 open, long) ==")
conds = [("gap<40%", lambda s: s["gap_open"] < 0.40),
         ("pm_rvol<1x", lambda s: s["pm_rvol"] < 1.0),
         ("pm_rvol 1-2x", lambda s: s["pm_rvol"].between(1, 2)),
         ("pm_rvol>=4x", lambda s: s["pm_rvol"] >= 4.0),
         ("gap>=40%", lambda s: s["gap_open"] >= 0.40),
         ("gap>=100%", lambda s: s["gap_open"] >= 1.0)]
for lab, cond in conds:
    for h in ["H1", "H2"]:
        sh = m[m["half"] == h]
        s = sh[cond(sh)]
        n, mu, t, td = tstats(s)
        print(f"{lab} {h}: n={n} mean={mu*100:+.3f}% t={t:+.2f} daily_t={td:+.2f}")