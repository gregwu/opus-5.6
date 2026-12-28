"""step5_desk.py (turn 3): DIVERGENCE ALONE on the desk scorer. K fixed before looking:
1h hold 7 bars, 4h hold 5 bars, daily hold 5 bars; or exit when the MACD line crosses under its
signal (same tf). Indicators: RSI14 and MACD line (Q.bull_div, confirm-bar). Grid 3 tf x 2 exits x
2 indicators = 12 settings (within the ~50 cap). Also per-group daily t for the best few.
"""
import sys
sys.path.insert(0, ".")
import pandas as pd
import backtests.quick as Q

data = Q.load()
K = {60: 7, 240: 5, "D": 5}  # fixed before looking

GROUPS = {
    "SOXL": ["SOXL"],
    "volatile": ["AMD", "MU", "NVDA", "SNDK", "LITE", "MRVL", "INTC", "TSLA"],
    "mega": ["AAPL", "MSFT", "GOOG", "GOOGL", "AMZN", "META", "AVGO"],
    "index": ["SPY", "QQQ", "IWM", "SPCX"],
}


def div_alone(d, tf=60, ind="rsi", exit_mode="hold"):
    b = Q.on(Q.rth(d), tf)
    if ind == "rsi":
        iv = Q.rsi(b.close, 14)
    else:
        iv = Q.macd(b.close, 12, 26, 9)[0]
    ev = Q.bull_div(b.low, iv)
    if exit_mode == "hold":
        pos = Q.hold(ev, K[tf])
    else:
        # MACD-line cross exit only makes sense with the MACD indicator (turn-3 bug: crossing RSI (0-100)
        # against the MACD signal (~0) never crosses down -> multi-year buy&hold, fake +300% nets).
        _, sig = Q.macd(b.close, 12, 26, 9)
        pos = Q.position(ev, Q.cross_down(iv, sig))
    return Q.back(pos, d)


for tf in (60, 240, "D"):
    for ind in ("rsi", "macd"):
        for exit_mode in ("hold", "macd_cross"):
            if exit_mode == "macd_cross" and ind == "rsi":
                continue  # meaningless: RSI (0-100) never crosses the MACD signal (~0); dropped in turn 3
            s = Q.score(data, div_alone, tf=tf, ind=ind, exit_mode=exit_mode)
            Q.report(s, f"div_alone tf={tf} ind={ind} exit={exit_mode} K={K[tf]}")
            tr = s["trades"]
            for g, syms in GROUPS.items():
                sub = tr[tr["symbol"].isin(syms)]
                row = []
                for h in ("half 1", "half 2"):
                    a, b = Q.HALVES[h]
                    m = (sub["entry_at"] >= pd.Timestamp(a)) & (sub["entry_at"] < pd.Timestamp(b) + pd.Timedelta(days=1))
                    x = Q.stats(sub[m])
                    row.append(f"{h[-1]}: n={x['trades']} dt={x['t_daily']:+.2f} m={x['mean_net']*100:+.2f}%")
                print(f"    {g:9s} " + " | ".join(row))
            sys.stdout.flush()