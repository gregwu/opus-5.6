"""step8_desk.py (turn 9): rustish's LIVE version, exactly (brief step 8). Desk scorer (backtests/quick.py).

8a: double_rsi RSI 14/50, the step-1 %B ladder (LADDER {0:(30,240),1:(30,240),2:(240,120),3:(240,60),4:(240,30)}),
    but bars built over ALL session minutes (pre-market + regular; the desk's minute files have NO after-hours, so
    24-hour sessions cannot be rebuilt) and daily %B over those all-session days.
8b: SOXL's own settings (strategies/double_rsi_tickers.json): %B on the last closed 30m bar, RSI 9/30,
    buy_tf 240,30,240,240,240 / sell_tf 60,60,60,30,60 by level, 3% stop under the entry price.
    The 5-minute 'ema9_reclaim' entry filter is NOT restated and is left out.
Fills at the next bar's open, costs 0.1% per side (0.2% round trip). Halves per Q.HALVES.
"""
import sys, time
sys.path.insert(0, ".")
import numpy as np
import pandas as pd
import backtests.quick as Q
from backtests.minute_tools import et_minutes

LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}


def _all_session_daily(d):
    """Daily bars over ALL session minutes (pre-market + regular), one per ET date, placed at the day's last 1m
    bar; a final day that has not reached the 16:00 ET close is dropped (as daily() drops an incomplete day).
    Index alignment: every per-day aggregate is indexed by the ET date, then mapped to the day's last UTC bar
    timestamp for placement (so to_minutes carries it from there)."""
    et = pd.DatetimeIndex(d.index).tz_localize("UTC").tz_convert("America/New_York")
    day = pd.DatetimeIndex(et.normalize())                      # tz-aware ET dates, one per bar
    g = d.groupby(day)
    close = g["close"].last()                                   # indexed by ET date
    last_utc = d.index.to_series().groupby(day).max()           # day's last UTC bar-start timestamp, by ET date
    maxcm = pd.Series(et_minutes(d.index).values, index=day).groupby(level=0).max()  # day-complete: a bar closing >=16:00 ET
    ok = maxcm.reindex(close.index).fillna(False) >= 960
    close = close[ok]
    close.index = pd.DatetimeIndex(last_utc.reindex(close.index), name=d.index.name)
    return pd.DataFrame({"close": close})


def double_rsi_all(d, fast=14, slow=50):
    """8a: step-1 double_rsi but on all-session bars and all-session daily %B."""
    b = _all_session_daily(d)
    pb = Q.pctb(b.close)                              # %B on all-session daily closes
    pb_1m = Q.back(pb, d)                             # carry to 1m bars
    level = pd.cut(pb_1m, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)
    buy = pd.Series(False, index=d.index)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(d, tf).close
        a, b2 = Q.rsi(c, fast), Q.rsi(c, slow)
        buy |= Q.at(Q.cross_up(a, b2), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        sell |= Q.at(Q.cross_down(a, b2), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, sell)


def soxl_live(d, fast=9, slow=30, stop_pct=0.03):
    """8b: SOXL's own settings with a 3% stop under the entry price (entry = open of the bar after the signal).
    Stop decided at a bar's close -> fills at the next bar's open (desk convention), so a gap through the stop
    fills worse than 3%. Bar loop is sequential because the stop level depends on each trade's own entry."""
    pb = Q.back(Q.pctb(Q.on(d, 30).close), d)                       # %B on the last closed 30m bar, all session
    level = pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1)
    BUY_TF = [240, 30, 240, 240, 240]
    SELL_TF = [60, 60, 60, 30, 60]
    buy = pd.Series(False, index=d.index)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 240):
        c = Q.on(d, tf).close
        a, b = Q.rsi(c, fast), Q.rsi(c, slow)
        buy |= Q.at(Q.cross_up(a, b), d) & level.isin([k for k, v in enumerate(BUY_TF) if v == tf])
        sell |= Q.at(Q.cross_down(a, b), d) & level.isin([k for k, v in enumerate(SELL_TF) if v == tf])
    bv, sv = buy.values, sell.values
    o, low = d["open"].values, d["low"].values
    n = len(d)
    pos = np.zeros(n)
    i = 0
    in_pos = False
    stop_px = np.inf
    entry_bar = -1
    while i < n:
        if not in_pos:
            if bv[i]:
                in_pos = True
                pos[i] = 1.0
                entry_bar = i
                stop_px = o[i + 1] * (1.0 - stop_pct) if i + 1 < n else np.inf
            i += 1
            continue
        if sv[i] or (i > entry_bar and low[i] <= stop_px):
            pos[i] = 0.0            # exit decided at this bar's close -> fills at the next bar's open
            in_pos = False
        else:
            pos[i] = 1.0
        i += 1
    return pd.Series(pos, index=d.index)


if __name__ == "__main__":
    GROUPS = {
        "SOXL": ["SOXL"],
        "volatile": ["AMD", "MU", "NVDA", "SNDK", "LITE", "MRVL", "INTC", "TSLA"],
        "mega": ["AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "META", "AVGO"],
        "index": ["SPY", "QQQ", "IWM", "SPCX"],
    }

    def per_group(tr, label):
        print(f"  -- {label}: per-group daily t per half --")
        for g, syms in GROUPS.items():
            sub = tr[tr["symbol"].isin(syms)]
            row = []
            for h in ("half 1", "half 2"):
                a, b = Q.HALVES[h]
                m = (sub["entry_at"] >= pd.Timestamp(a)) & (sub["entry_at"] < pd.Timestamp(b) + pd.Timedelta(days=1))
                x = Q.stats(sub[m])
                row.append(f"{h[-1]}: n={x['trades']} t_daily={x['t_daily']:+.2f} mean={x['mean_net']*100:+.2f}%")
            print(f"     {g:9s} " + " | ".join(row))

    def per_level(d, rule, label):
        rows = []
        for sym, dd in d.items():
            b = _all_session_daily(dd)
            pb = Q.pctb(b.close)
            lv_series = pd.cut(pb, [-1e9, 0, 0.25, 0.75, 1, 1e9], labels=False, right=False).fillna(-1).astype(float)
            lv = Q.back(lv_series, dd)
            pos = rule(dd)
            ent = pos.diff() == 1
            rows.append(pd.DataFrame({"symbol": sym, "entry_at": dd.index[ent], "level": lv[ent].values}))
        lv = pd.concat(rows, ignore_index=True)
        # turn 42 fix (monitor #442/#449 bug class): pre-window entries (2022-03..2024-03, AMD/MU/NVDA/SOXL)
        # get h=0 and are EXCLUDED from the per-half table; Q.score halves are windowed by entry date anyway.
        lv["h"] = lv["entry_at"].apply(lambda t: 1 if pd.Timestamp("2024-04-01") <= t < pd.Timestamp("2025-07-01")
                                       else (2 if t >= pd.Timestamp("2025-07-01") else 0))
        lv = lv[lv["h"].isin([1, 2])]
        print(f"  -- {label}: %B-level entry counts per half --")
        print(lv.groupby(["level", "h"]).size().unstack(fill_value=0).to_string())

    t0 = time.time()
    data = Q.load()
    print(f"loaded {len(data)} tickers in {time.time()-t0:.1f}s")

    # check: all-session daily close == RTH daily close (data ends each day at the 15:59 ET bar)
    bad = 0
    for sym, d in data.items():
        a = _all_session_daily(d).close
        r = Q.on(Q.rth(d), "D").close
        j = a.reindex(r.index.union(a.index)).dropna()
        bad += int((a.reindex(j.index) != r.reindex(j.index)).sum())
    print(f"all-session vs RTH daily close: {bad} differing day-closes over {len(data)} tickers")

    print("\n== 8a: double_rsi 14/50 ladder, ALL-SESSION bars (pre-market + regular; no after-hours in data) ==")
    t1 = time.time()
    s = Q.score(data, double_rsi_all)
    Q.report(s, "8a double_rsi all-session")
    per_group(s["trades"], "8a all-session")
    per_level(data, double_rsi_all, "8a all-session")
    print(f"  ({time.time()-t1:.1f}s)")

    print("\n== 8b: SOXL live settings, RSI 9/30, 3% stop, no ema9_reclaim ==")
    data_soxl = Q.load(["SOXL"])
    d = data_soxl["SOXL"]
    print(f"  SOXL rows: {len(d)}  ({d.index[0]} .. {d.index[-1]})")
    t2 = time.time()
    s2 = Q.score(data_soxl, soxl_live)
    Q.report(s2, "8b SOXL live +3% stop")
    print(f"  ({time.time()-t2:.1f}s)")
    # stop-out share of trades
    tr = s2["trades"]
    print(f"  SOXL live trades: {len(tr)}; mean net {tr['net'].mean()*100:+.3f}%")