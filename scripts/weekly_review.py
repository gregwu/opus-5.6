"""scripts/weekly_review.py: one command for the Sunday review (run on a COPY of the project).

    python scripts/weekly_review.py --data data/demo_ETHUSDT_1h.csv

1. asks the bandit what to work on
2. runs the honest backtest for each rule in the library, counting every trial so far
3. runs the champion/challenger gate for each challenger
4. writes reports/weekly.md
"""
import argparse, os, subprocess, sys
import pandas as pd

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
os.chdir(ROOT)
from backtests.run import RULES, split_backtest, tstat, luck_bar  # noqa: E402
from backtests import trials as T  # noqa: E402
from coach.promote import gate  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--data", default="data/demo_ETHUSDT_1h.csv")
ap.add_argument("--champion", default="trend50")
ap.add_argument("--exam", default="2026-11-01")
a = ap.parse_args()

focus = subprocess.run([sys.executable, "coach/next_focus.py", "pick"], capture_output=True, text=True).stdout.strip()
df = pd.read_csv(a.data, index_col=0, parse_dates=True)
exam = pd.Timestamp(a.exam)
lines = ["# Weekly review", "", "Data: `%s` (simulated demo data if the name starts with demo_)" % a.data,
         "Exam from: %s · trials logged before this run: %d" % (exam.date(), T.count()), "Bandit: " + focus, "",
         "## Rules on the exam", "", "| Rule | Trades | t-stat | Luck bar | Verdict |", "|---|---|---|---|---|"]
n = T.count()
skipped = set()
for name, fn in RULES.items():
    try:
        pnl, pos = split_backtest(df, fn, exam)["exam"]
    except KeyError as e:  # rule needs a column this data file lacks: not tested, not a trial
        skipped.add(name)
        lines.append("| %s | - | - | - | not tested: %s |" % (name, e.args[0].split(",")[0]))
        continue
    n += 1
    t = tstat(pnl)
    trades = pos.attrs["changes"]
    bar = max(3.0, luck_bar(n))
    ok = t > bar and trades >= 100
    T.add("%s on %s" % (name, os.path.basename(a.data)), "new ideas", "weekly_review", "PASS" if ok else "REJECT")
    lines.append("| %s | %d | %.2f | %.2f | %s |" % (name, trades, t, bar, "PASS" if ok else "REJECT"))

lines += ["", "## Champion vs challengers", "", "| Challenger | t | bar | gain t | DD chall / champ | Result |", "|---|---|---|---|---|---|"]
champ, _ = split_backtest(df, RULES[a.champion], exam)["exam"]
for name in RULES:
    if name == a.champion or name in skipped:
        continue
    n = T.count() + 1
    chall, _ = split_backtest(df, RULES[name], exam)["exam"]
    g = gate(champ, chall, n)
    T.add("challenger %s vs %s" % (name, a.champion), "entries", "coach", "PROMOTED" if g["promoted"] else "REJECTED")
    lines.append("| %s | %.2f | %.2f | %.2f | %.1f%% / %.1f%% | %s |" % (
        name, g["t_challenger"], g["luck_bar"], g["t_gain_vs_champion"], g["dd_challenger"] * 100, g["dd_champion"] * 100,
        "PROMOTED" if g["promoted"] else "REJECTED"))
lines += ["", "The first honest run will reject almost everything. That's not a broken desk.",
          "That's every bad strategy you'll never lose money on.", ""]
os.makedirs("reports", exist_ok=True)
open("reports/weekly.md", "w").write("\n".join(lines))
print("\n".join(lines))
