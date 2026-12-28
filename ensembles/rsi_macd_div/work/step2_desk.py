"""step2_desk.py (turn 4): decomposition of the two ladder rules that had any volume (step 1/3).
Every cell: trades, mean net after 0.2% round trip, trade t, entry days, daily t, win, per half.
Fixed before running: 2 rules (double_rsi 14/50 ladder; macd_form 12/26/9 ladder cross/cross),
3 cut dimensions (entry %B level, buy timeframe implied by level, ticker group). No sweep.
Level = last CLOSED daily bar's %B (Q.back onto 1m), cut [-1e9,0,0.25,0.75,1,1e9], right=False.
"""
import sys
sys.path.insert(0, ".")
import importlib.util
import pandas as pd
import backtests.quick as Q

spec = importlib.util.spec_from_file_location("s1", "ensembles/rsi_macd_div/work/step1_desk.py")
# do NOT exec step1_desk (it runs its own reports); re-declare the two rules here, identical code.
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


def macd_form(d, fast=12, slow=26, sig=9):
    r = Q.rth(d)
    level = _level(d)
    buy = pd.Series(False, index=d.index)
    sell = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        line, signal = Q.macd(c, fast, slow, sig)
        buy |= Q.at(Q.cross_up(line, signal), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        sell |= Q.at(Q.cross_down(line, signal), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, sell)


GROUPS = {
    "SOXL": ["SOXL"],
    "volatile": ["AMD", "MU", "NVDA", "SNDK", "LITE", "MRVL", "INTC", "TSLA"],
    "mega": ["AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "META", "AVGO"],
    "index": ["SPY", "QQQ", "IWM", "SPCX"],
}
BUY_TF = {0: 30, 1: 30, 2: 240, 3: 240, 4: 240}


def level_at_entry(sym, d, tr):
    lv = Q.back(_level(d).astype(float), d)          # level held on 1m bars
    idx = {t: i for i, t in enumerate(d.index)}
    pos = lv.values
    out = []
    for t in tr["entry_at"]:
        i = idx.get(t)
        out.append(pos[i] if i is not None else float("nan"))
    return out


data = Q.load()
print("tickers:", len(data), "rows:", sum(len(d) for d in data.values()))

RULES = [("double_rsi 14/50 ladder", double_rsi, {}),
         ("macd_form 12/26/9 ladder cross/cross", macd_form, {})]

for label, rule, kw in RULES:
    s = Q.score(data, rule, **kw)
    Q.report(s, label + "  [baseline re-check]")
    tr = s["trades"].copy()
    # attach %B level at each trade's entry
    lv = []
    for sym, d in data.items():
        m = tr["symbol"] == sym
        sub = tr[m]
        lv.append(pd.Series(level_at_entry(sym, d, sub)))
    tr["level"] = pd.concat(lv, ignore_index=True)
    tr["buy_tf"] = tr["level"].map(BUY_TF)
    grp = {t: g for g, syms in GROUPS.items() for t in syms}
    tr["group"] = tr["symbol"].map(grp)
    # turn 40 fix (monitor #442 #3): halves must be the practice WINDOWS, not "before 2025-07-01".
    # h=0 marks entries before 2024-04-01 (AMD/MU/NVDA/SOXL start 2022); excluded from all tables.
    tr["h"] = tr["entry_at"].apply(lambda t: 1 if pd.Timestamp("2024-04-01") <= t < pd.Timestamp("2025-07-01")
                                   else (2 if t >= pd.Timestamp("2025-07-01") else 0))
    tr.to_csv("ensembles/rsi_macd_div/work/step2_trades.csv", index=False)

    print(f"-- {label}: per ticker --")
    rows = []
    for sym, sub in tr.groupby("symbol"):
        r = {"sym": sym}
        for h in (1, 2):
            x = Q.stats(sub[sub["h"] == h])
            r[f"h{h}_trades"] = x["trades"]
            r[f"h{h}_mean%"] = round(x["mean_net"] * 100, 3)
            r[f"h{h}_dailyt"] = round(x["t_daily"], 2)
        rows.append(r)
    print(pd.DataFrame(rows).to_string(index=False))
    sys.stdout.flush()

    for dim in ("level", "buy_tf", "group"):
        print(f"-- {label}: per {dim} (rate per half) --")
        rows = []
        for val, sub in tr.groupby(dim):
            r = {"cell": val}
            for h in (1, 2):
                x = Q.stats(sub[sub["h"] == h])
                r[f"h{h}_trades"] = x["trades"]
                r[f"h{h}_mean%"] = round(x["mean_net"] * 100, 3)
                r[f"h{h}_t"] = round(x["t"], 2)
                r[f"h{h}_days"] = x["days"]
                r[f"h{h}_dailyt"] = round(x["t_daily"], 2)
                r[f"h{h}_win%"] = round(x["win"] * 100, 1)
            rows.append(r)
        print(pd.DataFrame(rows).to_string(index=False))
        sys.stdout.flush()

# per-ticker per-half done inside the rule loop above (fixed in-memory; the CSV was overwritten by rule 2)