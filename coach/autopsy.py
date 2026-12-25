"""coach/autopsy.py: nightly trade autopsy on the PAPER trade log. Numbers, not feelings.

    python coach/autopsy.py reports/paper_trades.csv --date 2026-12-21

Expected trade-log columns: closed_at, symbol, side, expected_fill, actual_fill, costs,
worst_point_r, best_point_r, pnl_r, funding_pct_rank, vol_at_entry, rule_followed
"""
import argparse, os
import pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("log")
ap.add_argument("--date", required=True)
a = ap.parse_args()
df = pd.read_csv(a.log, parse_dates=["closed_at"])
day = df[df["closed_at"].dt.strftime("%Y-%m-%d") == a.date]
os.makedirs("journal", exist_ok=True)
lines = [f"# Trade autopsy {a.date} (paper account)", ""]
if day.empty:
    lines.append("No paper trades closed today. Lesson: none.")
for _, r in day.iterrows():
    slip = (r.actual_fill - r.expected_fill) / r.expected_fill * (1 if r.side == "long" else -1) * 100
    lines += [
        f"TRADE {r.symbol} {r.side} · {'lost' if r.pnl_r < 0 else 'made'} {abs(r.pnl_r):.2f}x what we risked",
        f"FILL expected {r.expected_fill:,.1f} · got {r.actual_fill:,.1f} · slippage {slip:.2f}%",
        f"WORST POINT {r.worst_point_r:+.2f}x risk · BEST POINT {r.best_point_r:+.2f}x risk · costs ${r.costs:.2f}"
        + (f" ({r.costs / abs(r.pnl_usd / r.pnl_r):.4f}x risk)" if "pnl_usd" in r and r.pnl_r else ""),
        f"CONTEXT funding percentile {r.funding_pct_rank:.0f} at entry · volatility {r.vol_at_entry}",
        f"RULE {'followed' if bool(r.rule_followed) else 'NOT followed'}",
        "",
    ]
lines += ["LESSON <the Coach writes ONE testable lesson here>", ""]
path = f"journal/{a.date}.md"
open(path, "w").write("\n".join(lines))
print("wrote", path, "| trades:", len(day))
