"""step1_desk.py (turn 3): rebuild Double RSI defaults + MACD form with the DESK scorer (backtests/quick.py).
Turn-2 numbers came from work/engine.py which greg found had misaligned exits; re-measure here.
Grid fixed before running (8 settings):
  A. double_rsi RSI14/50 cross/cross, %B ladder (QUICK.md ex.2)
  B. macd_form ladder cross/cross: (12,26,9), (5,34,5)
  C. macd_form ladder cross-buy / below-sell: (12,26,9)
  D. same-tf MACD cross/cross on RTH bars: tf 30, 60, 120, 240
Then per-ticker-group daily t and per-%B-level counts for the ladder variants.
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
print("tickers:", len(data), "rows:", sum(len(d) for d in data.values()))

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


def macd_form(d, fast=12, slow=26, sig=9, sell_rule="cross"):
    r = Q.rth(d)
    level = _level(d)
    buy = pd.Series(False, index=d.index)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        line, signal = Q.macd(c, fast, slow, sig)
        buy |= Q.at(Q.cross_up(line, signal), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        if sell_rule == "cross":
            sell |= Q.at(Q.cross_down(line, signal), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
        else:  # below: any close of the sell tf with line under signal
            sell |= Q.back(line <= signal, d).astype(bool) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, sell)


def macd_sametf(d, fast=12, slow=26, sig=9, tf=60):
    b = Q.on(Q.rth(d), tf)
    line, signal = Q.macd(b.close, fast, slow, sig)
    return Q.back(Q.position(Q.cross_up(line, signal), Q.cross_down(line, signal)), d)


GROUPS = {
    "SOXL": ["SOXL"],
    "volatile": ["AMD", "MU", "NVDA", "SNDK", "LITE", "MRVL", "INTC", "TSLA"],
    "mega": ["AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "META", "AVGO"],
    "index": ["SPY", "QQQ", "IWM", "SPCX"],
}

SETTINGS = [
    ("double_rsi 14/50 ladder", double_rsi, {}),
    ("macd_form 12/26/9 ladder cross/cross", macd_form, dict(fast=12, slow=26, sig=9)),
    ("macd_form 5/34/5 ladder cross/cross", macd_form, dict(fast=5, slow=34, sig=5)),
    ("macd_form 12/26/9 ladder cross/below", macd_form, dict(fast=12, slow=26, sig=9, sell_rule="below")),
    ("macd_sametf 12/26/9 tf=30", macd_sametf, dict(tf=30)),
    ("macd_sametf 12/26/9 tf=60", macd_sametf, dict(tf=60)),
    ("macd_sametf 12/26/9 tf=120", macd_sametf, dict(tf=120)),
    ("macd_sametf 12/26/9 tf=240", macd_sametf, dict(tf=240)),
]

for label, rule, kw in SETTINGS:
    s = Q.score(data, rule, **kw)
    Q.report(s, label)
    # per-group daily t per half
    tr = s["trades"]
    for g, syms in GROUPS.items():
        sub = tr[tr["symbol"].isin(syms)]
        row = []
        for h in ("half 1", "half 2"):
            a, b = Q.HALVES[h]
            m = (sub["entry_at"] >= pd.Timestamp(a)) & (sub["entry_at"] < pd.Timestamp(b) + pd.Timedelta(days=1))
            x = Q.stats(sub[m])
            row.append(f"{h}: n={x['trades']} t_daily={x['t_daily']:+.2f} mean={x['mean_net']*100:+.2f}%")
        print(f"    {g:9s} " + " | ".join(row))
    sys.stdout.flush()

# per-%B-level for double_rsi defaults and macd_form 12/26/9
for label, rule, kw in [("double_rsi", double_rsi, {}), ("macd12", macd_form, dict(fast=12, slow=26, sig=9))]:
    tr = Q.score(data, rule, **kw)["trades"]
    print(f"-- per entry: %B level counts (all data) for {label} --")
    # rebuild level at each entry via a per-ticker pass
    rows = []
    for sym, d in data.items():
        level = _level(d)
        lv = Q.back(level.astype(float), d)
        pos = rule(d, **kw)
        ent = (pos.diff() == 1)
        rows.append(pd.DataFrame({"symbol": sym, "entry_at": d.index[ent], "level": lv[ent].values}))
    lv = pd.concat(rows, ignore_index=True)
    lv["h"] = lv["entry_at"].apply(lambda t: 1 if t < pd.Timestamp("2025-07-01") else 2)
    print(lv.groupby(["level", "h"]).size().unstack(fill_value=0).to_string())
    sys.stdout.flush()