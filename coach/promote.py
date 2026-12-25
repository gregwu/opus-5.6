"""coach/promote.py: the champion vs challenger gate. The challenger goes live only if it wins all three:

1. its t-stat clears the luck bar, counting EVERY change ever tried
2. it beats the champion hour by hour on exam data, with t > 2
3. its worst losing stretch is no more than 1.2x the champion's

    python coach/promote.py data/demo_ETHUSDT_1h.csv --champion trend50 --challenger trend50_funding --trials 3 --exam 2026-11-01
"""
import argparse, math, os, sys
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from backtests.run import RULES, backtest, luck_bar, split_backtest, tstat  # noqa: E402


def max_drawdown(pnl):
    eq = (1 + pnl).cumprod()
    return float((1 - eq / eq.cummax()).max())


def gate(champ_pnl, chall_pnl, trials, min_trades=100):
    t_ch = tstat(chall_pnl)
    bar = max(3.0, luck_bar(trials))
    trades = None
    diff = chall_pnl - champ_pnl
    t_gain = tstat(diff)
    dd_c, dd_h = max_drawdown(chall_pnl), max_drawdown(champ_pnl)
    c1 = t_ch > bar
    c2 = t_gain > 2
    c3 = dd_c <= 1.2 * dd_h
    return {"t_challenger": t_ch, "luck_bar": bar, "t_gain_vs_champion": t_gain,
            "dd_challenger": dd_c, "dd_champion": dd_h,
            "checks": [c1, c2, c3], "promoted": c1 and c2 and c3}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--champion", default="trend50", choices=list(RULES))
    ap.add_argument("--challenger", default="trend50_funding", choices=list(RULES))
    ap.add_argument("--trials", type=int, required=True, help="every idea AND change ever tried")
    ap.add_argument("--exam", default="2026-11-01")
    a = ap.parse_args()
    df = pd.read_csv(a.csv, index_col=0, parse_dates=True)
    champ, _ = split_backtest(df, RULES[a.champion], a.exam)["exam"]  # full-history signal, exam rows scored
    chall, pos = split_backtest(df, RULES[a.challenger], a.exam)["exam"]
    g = gate(champ, chall, a.trials)
    names = ["1 t-stat clears luck bar", "2 beats champion (t > 2)", "3 drawdown <= 1.2x champion"]
    for n, ok in zip(names, g["checks"]):
        print(f"{n}: {'PASS' if ok else 'FAIL'}")
    print(f"challenger t={g['t_challenger']:.2f} bar={g['luck_bar']:.2f} | gain t={g['t_gain_vs_champion']:.2f} | "
          f"worst stretch challenger {g['dd_challenger']*100:.1f}% vs champion {g['dd_champion']*100:.1f}%")
    print("RESULT:", "PROMOTED (starts again at rung 1; YOU sign every rung)" if g["promoted"] else "REJECTED")
