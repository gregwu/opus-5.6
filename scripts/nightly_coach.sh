#!/usr/bin/env bash
# scripts/nightly_coach.sh: the Coach's nightly trade autopsy on the LOCAL model. PAPER ONLY.
#
#   scripts/nightly_coach.sh [YYYY-MM-DD] [trade log]     defaults: today (New York date), reports/paper_trades_SOXL.csv
#
# 1. counts paper trades closed that day; with none, it stops here (no model call, no journal)
# 2. runs the Coach role in a sandbox via scripts/local_agent.sh (local vLLM model, no network, no .env)
# 3. copies back ONLY a new journal/<date>.md and lines appended to lessons.md / reports/trials.csv
#    (scripts/apply_allowlist.py); everything else the agent changed stays in the sandbox, reported
# Run by the desk manager (scripts/desk_schedule.py), times in UTC. 21:30 UTC = 16:30 EST / 17:30 EDT, after the last paper step.
# PATH must include hermes (~/.local/bin):
#   30 21 * * 1-5 PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin /home/greg/git/opus-5.6/scripts/nightly_coach.sh >> /home/greg/git/opus-5.6/logs/nightly_coach.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
DAY=${1:-$(TZ=America/New_York date +%F)}
TRADES=${2:-reports/paper_trades_SOXL.csv}
PY=.venv/bin/python
echo "== $(date -u +%FT%TZ) nightly coach for $DAY on $TRADES"

[ -f "$TRADES" ] || { echo "no trade log at $TRADES: nothing to review"; exit 0; }
N=$($PY -c 'import sys,pandas as pd
d=pd.read_csv(sys.argv[1],parse_dates=["closed_at"])
print(int((d["closed_at"].dt.strftime("%Y-%m-%d")==sys.argv[2]).sum()))' "$TRADES" "$DAY")
if [ "$N" -eq 0 ]; then echo "no paper trades closed on $DAY: no autopsy, no model call"; exit 0; fi
[ -e "journal/$DAY.md" ] && { echo "journal/$DAY.md already exists: not overwriting"; exit 0; }

read -r RULE KIND < <($PY scripts/paper_rule.py)
if [ "$KIND" = champion ]; then
  RULE_NOTE="These trades come from the playbook CHAMPION rule $RULE: a rule that passed the exam, so lessons here are about a real candidate."
else
  RULE_NOTE="These trades come from the DEMO rule $RULE (no rule has survived the exam yet): it only exercises the plumbing, so write lessons about execution and costs, not about whether the rule works."
fi
TASK="Nightly trade autopsy for $DAY ($N paper trade(s) closed that day) from $TRADES.
$RULE_NOTE
1. Run: python coach/autopsy.py $TRADES --date $DAY   (it drafts journal/$DAY.md)
2. Correct the draft so every line is true for THIS log, then finish it:
   - In this paper log, expected_fill is the ENTRY price and actual_fill is the EXIT price. Paper fills have no
     slippage by construction. Replace each FILL line with: entry <expected_fill> · exit <actual_fill> · slippage not measured (paper).
   - funding_pct_rank is a placeholder 50 when the data has no funding (SOXL never has). Write funding: not measured.
   - UNITS: costs and pnl_usd are in DOLLARS. worst_point_r, best_point_r and pnl_r are multiples of the dollars RISKED
     on the trade (risked dollars = pnl_usd / pnl_r). Never write a dollar amount with an r suffix; to compare costs
     with the _r columns, convert first (costs / risked dollars), as the draft's COSTS line already does.
   - Replace 'LESSON <the Coach writes ONE testable lesson here>' with ONE lesson written as a testable rule, backed by the numbers above it.
3. Append exactly ONE row to the table at the end of lessons.md:
   | $DAY | <the lesson> | <the key numbers> | 0 | 0 |
4. Change nothing else. Do not log trials (an autopsy runs no backtest). Do not touch risk/."

SBFILE=$(mktemp)
trap 'rm -f "$SBFILE"' EXIT
set +e
LOCAL_AGENT_SANDBOX_FILE="$SBFILE" MAX_TURNS="${MAX_TURNS:-30}" scripts/local_agent.sh coach "$TASK"
STATUS=$?
set -e
SANDBOX=$(cat "$SBFILE" 2>/dev/null || true)
if [ "$STATUS" -ne 0 ] || [ -z "$SANDBOX" ]; then echo "coach run failed (exit $STATUS): nothing applied"; exit 1; fi
echo "== allowlist"
$PY scripts/apply_allowlist.py "$SANDBOX"
