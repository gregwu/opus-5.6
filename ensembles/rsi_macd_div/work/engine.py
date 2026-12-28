"""Step 1/2/3 engine: Double RSI (and MACD form) on RTH tf bars built from data/minute_sip.

Conventions (see notes/2026-12-28-1.md):
- 1m bars restricted to RTH (bar start minute ET in [570,960)), bucketed by session offset -> tf bars
  (30/60/120/240). A tf bar is known only at its last minute's close.
- Daily %B from desk daily(d) (15:59 ET close), Bollinger(20,2); level taken from last CLOSED daily bar
  at the signal bar's completion (merge_asof).
- Wilder RSI / MACD. Buy: fast crosses OVER slow (on buy_tf). Sell: cross back UNDER (rule 'cross')
  or any close with fast under slow (rule 'below') on sell_tf. Entry at next tf bar open, exit likewise.
- Cost 0.1%/side. Net = (1-0.001)/(1+0.001)*exit/entry - 1.
"""
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))
import numpy as np
import pandas as pd
from backtests.minute_tools import daily

TICKERS = ["AAPL","AMD","AMZN","AVGO","GOOG","GOOGL","INTC","IWM","LITE","META",
           "MRVL","MSFT","MU","NVDA","QQQ","SNDK","SOXL","SPCX","SPY","TSLA"]
H1 = ("2024-04-01","2025-06-30"); H2 = ("2025-07-01","2026-10-31")

def load_1m(t):
    d = pd.read_csv(f"data/minute_sip/{t}_1m.csv", parse_dates=["timestamp"]).set_index("timestamp")
    return d

def rth_bucket(d, tf):
    """tf-minute RTH bars bucketed by session offset. Index = last 1m bar of each bucket (UTC)."""
    idx = d.index
    mins = idx.hour*60 + idx.minute  # UTC minute-of-day; RTH test needs ET, but we bucket by offset anyway
    # use offset-based bucketing on the UTC index restricted to the RTH window of each day
    # ET: RTH minutes 570..959 of the 1m bar START. Compute ET hour via fixed offset fallback:
    # timestamps here are UTC; ET = UTC-4/-5. Simpler: use pd to convert.
    et = idx.tz_localize("UTC").tz_convert("America/New_York")
    et_min = et.hour*60 + et.minute
    m = (et_min >= 570) & (et_min < 960)
    dd = d[m]
    et2 = pd.DatetimeIndex(et[m])
    day = et2.normalize()
    key_off = et_min[m] - 570          # minute offset within session
    bucket = (key_off // tf) * tf      # bucket start offset
    cols = ["open", "high", "low", "close"] + (["volume"] if "volume" in d.columns else [])
    x = pd.DataFrame({"day": day, "off": bucket}, index=dd.index)
    for cn in cols:
        x[cn] = dd[cn].values
    b = x.groupby(["day","off"]).agg(open=("open","first"), high=("high","max"),
                                     low=("low","min"), close=("close","last"),
                                     **({"volume": ("volume","sum")} if "volume" in cols else {})).reset_index()
    # completion time: bucket start offset + tf minutes after 09:30 ET, converted to UTC naive
    # b["day"] keeps ET tz; strip it first (values are ET wall-clock), then localize as ET.
    day_naive = pd.DatetimeIndex(pd.DatetimeIndex(b["day"].values).tz_localize(None))
    comp = (day_naive + pd.Timedelta(hours=9, minutes=30)
            + pd.to_timedelta(b["off"].values + tf, unit="m"))
    comp = comp.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
    b.index = comp
    b = b.sort_index()
    return b

def wilder_rsi(close, n):
    d = close.diff()
    up = d.clip(lower=0.0); dn = -d.clip(upper=0.0)
    a = up.ewm(alpha=1/n, min_periods=n, adjust=False).mean()
    b = dn.ewm(alpha=1/n, min_periods=n, adjust=False).mean()
    rs = a/b
    return 100 - 100/(1+rs)

def ema(close, n):
    return close.ewm(span=n, adjust=False, min_periods=n).mean()

def macd_line(close, f=12, s=26):
    return ema(close, f) - ema(close, s)

def pctb_level(dclose):
    """daily bars -> %B and level. Index = daily bar COMPLETION (15:59 ET UTC-naive, desk daily())."""
    c = dclose["close"]
    mid = c.rolling(20).mean(); sd = c.rolling(20).std(ddof=0)
    pb = (c - (mid - 2*sd)) / (4*sd)
    # five levels split at %B 0, 0.25, 0.75, 1 (lowest %B level first)
    lv = pd.cut(pb, bins=[-np.inf,0,0.25,0.75,1,np.inf], labels=[0,1,2,3,4], right=False)
    out = pd.DataFrame({"pb": pb, "level": lv.astype(float)})
    out.index = pd.DatetimeIndex(dclose.index)
    return out

def cross_over(a, b):
    return (a > b) & (a.shift(1) <= b.shift(1))

def cross_under(a, b):
    return (a < b) & (a.shift(1) >= b.shift(1))

def simulate(bars_tf, buy_sig, sell_sig, entry_next=True, force_close=False):
    """buy_sig/sell_sig: boolean Series on bars_tf index (known at bar completion).
    Enter at next bar open after buy signal bar; exit at next bar open after sell signal (or last close)."""
    o = bars_tf["open"].values; c = bars_tf["close"].values
    bs = buy_sig.values; ss = sell_sig.values
    n = len(o)
    trades = []
    in_pos = False; ep = None; es = None
    k = 0
    # signal at bar i is known at bar i's close; entry at bar i+1 open; exit at bar j+1 open after sell at bar j
    i = 0
    while i < n-1:
        if not in_pos and bs[i]:
            in_pos = True; ep = o[i+1]; es = bars_tf.index[i+1]
            ei = i+1
        elif in_pos and ss[i]:
            xp = o[i+1] if i+1 < n else c[-1]
            xt = bars_tf.index[i+1] if i+1 < n else bars_tf.index[-1]
            net = (1-0.001)/(1+0.001) * xp/ep - 1
            trades.append((es, xt, ep, xp, net))
            in_pos = False
        i += 1
    if in_pos:
        xp = c[-1]; xt = bars_tf.index[-1]
        net = (1-0.001)/(1+0.001) * xp/ep - 1
        trades.append((es, xt, ep, xp, net))
    return pd.DataFrame(trades, columns=["entry_ts","exit_ts","entry_price","exit_price","net"])

def run_ticker(t, mode="rsi", fast=14, slow=50, sell_rule="cross",
               tf_map=None, tfs=(30,60,120,240), start=None, end=None):
    """mode 'rsi' -> RSI(fast)/RSI(slow); 'macd12' -> MACD(12,26,9); 'macd5' -> MACD(5,34,5)."""
    tf_map = tf_map or {0:(30,240),1:(30,240),2:(240,120),3:(240,60),4:(240,30)}
    d = load_1m(t)
    db = daily(d)
    pl = pctb_level(db)
    # tf bars per timeframe (cache on disk for reuse)
    tb = {}
    for tf in sorted(set(tf_map[k][0] for k in tf_map) | set(tf_map[k][1] for k in tf_map)):
        cache = f"ensembles/rsi_macd_div/work/bars_{t}_{tf}.pkl"
        if os.path.exists(cache):
            tb[tf] = pd.read_pickle(cache)
        else:
            tb[tf] = rth_bucket(d, tf)
            tb[tf].to_pickle(cache)
    rows = []
    for k,(btf,stf) in tf_map.items():
        bb = tb[btf]
        # indicators on bb
        if mode == "rsi":
            f = wilder_rsi(bb["close"], fast); s = wilder_rsi(bb["close"], slow)
        elif mode == "macd12":
            ml = macd_line(bb["close"],12,26); sig = ema(ml,9); f, s = ml, sig
        elif mode == "macd5":
            ml = macd_line(bb["close"],5,34); sig = ema(ml,5); f, s = ml, sig
        else:
            raise ValueError(mode)
        buy = cross_over(f, s).fillna(False)
        if sell_rule == "cross":
            sell = cross_under(f, s).fillna(False)
        else:  # below: any close with fast under slow
            sell = (f < s).fillna(False)
        # %B level from last CLOSED daily bar at signal bar completion
        lev = pl["level"].reindex(pl.index.union(bb.index)).ffill().reindex(bb.index)
        buy_k = buy & (lev == k)
        # simulate on this level's buy_tf; sell evaluated on stf bars
        sb = tb[stf]
        if mode == "rsi":
            f2 = wilder_rsi(sb["close"], fast); s2 = wilder_rsi(sb["close"], slow)
        elif mode == "macd12":
            ml2 = macd_line(sb["close"],12,26); f2, s2 = ml2, ema(ml2,9)
        else:
            ml2 = macd_line(sb["close"],5,34); f2, s2 = ml2, ema(ml2,5)
        sell2 = (cross_under(f2,s2) if sell_rule=="cross" else (f2<s2)).fillna(False)
        # merge sell signals onto bb timeline: a sell signal on sb known at sb completion; bb bars complete later-or-equal.
        # We run a combined loop on bb: buy when buy_k[i]; track sell from sb events mapped to bb index.
        sell_bb = pd.Series(False, index=bb.index)
        sm = sell2.reindex(sell2.index.union(bb.index)).ffill()
        # only the transition events matter; ffill holds 'under' state; use state change:
        st = sm.fillna(False)
        sell_bb = st & (~st.shift(1).fillna(False))  # first bar under on stf timeline approximated on bb grid
        tr = simulate(bb, buy_k, sell_bb)
        tr["level"] = k; tr["ticker"] = t; tr["buy_tf"] = btf; tr["sell_tf"] = stf
        rows.append(tr)
    if not rows:
        return pd.DataFrame(columns=["entry_ts","exit_ts","entry_price","exit_price","net","level","ticker"])
    tr = pd.concat(rows, ignore_index=True)
    tr["entry_ts"] = pd.to_datetime(tr["entry_ts"]); tr["exit_ts"] = pd.to_datetime(tr["exit_ts"])
    if start: tr = tr[tr["entry_ts"] >= start]
    if end:   tr = tr[tr["entry_ts"] <= end]
    return tr

def stats(tr, label=""):
    if len(tr)==0:
        return dict(label=label, n=0)
    r = tr["net"]
    t = r.mean()/(r.std(ddof=1)/np.sqrt(len(r))) if len(r)>1 and r.std(ddof=1)>0 else np.nan
    return dict(label=label, n=len(tr), mean_pct=round(100*r.mean(),3), t=round(float(t),2),
                win=round(100*(r>0).mean(),1))

if __name__ == "__main__":
    import time
    t0=time.time()
    out = {}
    for t in TICKERS:
        tr = run_ticker(t)
        out[t] = tr
        print(t, len(tr), "rows", round(time.time()-t0,1), "s", flush=True)
    alltr = pd.concat(out.values(), ignore_index=True)
    alltr.to_csv("ensembles/rsi_macd_div/work/double_rsi_defaults_trades.csv", index=False)
    print("TOTAL", len(alltr))