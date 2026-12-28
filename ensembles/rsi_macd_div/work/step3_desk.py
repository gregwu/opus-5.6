"""step3_desk.py (turn 41): MACD form of Double RSI with WINDOWED halves (the turn-40 fix, monitor #442/#449).

Fixed BEFORE running (brief step 3, no sweep): rules = macd_form ladder with (fast,slow,sig) in
{(5,34,5), (12,26,9)} x sell_rule in {cross, below}. sell_rule cross = MACD line crosses UNDER its
signal on the sell timeframe; below = ANY close of the sell timeframe with the line under the signal.
Baseline re-check: double_rsi 14/50 ladder (the step-1 rule, identical code to step2_desk.py).
Halves: h=1 entries 2024-04-01..2025-06-30, h=2 entries 2025-07-01..2026-10-31; entries before
2024-04-01 (AMD/MU/NVDA/SOXL start 2022-03) get h=0 and are EXCLUDED from every per-cell table
(the Q.score 'all' row still includes them -- labelled, per monitor #449).
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

LADDER = {0: (30, 240), 1: (30, 240), 2: (240, 120), 3: (240, 60), 4: (240, 30)}
BUY_TF = {0: 30, 1: 30, 2: 240, 3: 240, 4: 240}
GROUPS = {
    "SOXL": ["SOXL"],
    "volatile": ["AMD", "MU", "NVDA", "SNDK", "LITE", "MRVL", "INTC", "TSLA"],
    "mega": ["AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "META", "AVGO"],
    "index": ["SPY", "QQQ", "IWM", "SPCX"],
}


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


def macd_form(d, fast=5, slow=34, sig=5, sell="cross"):
    r = Q.rth(d)
    level = _level(d)
    buy = pd.Series(False, index=d.index)
    exit_ = pd.Series(False, index=d.index)
    for tf in (30, 60, 120, 240):
        c = Q.on(r, tf).close
        line, signal = Q.macd(c, fast, slow, sig)
        buy |= Q.at(Q.cross_up(line, signal), d) & level.isin([k for k, v in LADDER.items() if v[0] == tf])
        cond = Q.cross_down(line, signal) if sell == "cross" else (line < signal)
        exit_ |= Q.at(pd.Series(cond).fillna(False), d) & level.isin([k for k, v in LADDER.items() if v[1] == tf])
    return Q.position(buy, exit_)


def level_at_entry(d, tr):
    idx = {t: i for i, t in enumerate(d.index)}
    pos = _level(d).astype(float).values
    out = []
    for t in tr["entry_at"]:
        i = idx.get(t)
        out.append(pos[i] if i is not None else float("nan"))
    return out


data = Q.load()
print("tickers:", len(data), "rows:", sum(len(d) for d in data.values()))

RULES = [("baseline double_rsi 14/50 ladder", double_rsi, {}),
         ("macd_form 12/26/9 cross", macd_form, dict(fast=12, slow=26, sig=9, sell="cross")),
         ("macd_form 12/26/9 below", macd_form, dict(fast=12, slow=26, sig=9, sell="below")),
         ("macd_form 5/34/5 cross", macd_form, dict(fast=5, slow=34, sig=5, sell="cross")),
         ("macd_form 5/34/5 below", macd_form, dict(fast=5, slow=34, sig=5, sell="below"))]

for label, rule, kw in RULES:
    s = Q.score(data, rule, **kw)
    Q.report(s, label)
    tr = s["trades"].copy()
    lv = []
    for sym, d in data.items():
        sub = tr[tr["symbol"] == sym]
        lv.append(pd.Series(level_at_entry(d, sub), index=sub.index))
    tr["level"] = pd.concat(lv).sort_index()
    tr["buy_tf"] = tr["level"].map(BUY_TF)
    grp = {t: g for g, syms in GROUPS.items() for t in syms}
    tr["group"] = tr["symbol"].map(grp)
    tr["h"] = tr["entry_at"].apply(lambda t: 1 if pd.Timestamp("2024-04-01") <= t < pd.Timestamp("2025-07-01")
                                   else (2 if t >= pd.Timestamp("2025-07-01") else 0))
    w = tr[tr["h"].isin([1, 2])]
    for dim in ("level", "buy_tf", "group", "symbol"):
        print(f"-- {label}: per {dim} (windowed halves; h=0 pre-window excluded) --")
        rows = []
        for val, sub in w.groupby(dim):
            r = {"cell": val}
            for h in (1, 2):
                x = Q.stats(sub[sub["h"] == h])
                r[f"h{h}_n"] = x["trades"]
                r[f"h{h}_mean%"] = round(x["mean_net"] * 100, 3)
                r[f"h{h}_t"] = round(x["t"], 2)
                r[f"h{h}_dailyt"] = round(x["t_daily"], 2)
                r[f"h{h}_win%"] = round(x["win"] * 100, 1)
            rows.append(r)
        print(pd.DataFrame(rows).to_string(index=False))
        sys.stdout.flush()