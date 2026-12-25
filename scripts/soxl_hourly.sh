#!/usr/bin/env bash
# One hourly paper step for SOXL: refresh bars from Yahoo, then run the loop once. PAPER ONLY.
# If the refresh fails, the loop does not run (set -e): no decisions on stale data.
set -euo pipefail
cd "$(dirname "$0")/.."
exec 9>reports/.soxl_paper.lock   # one writer of the SOXL paper account at a time (scheduled step or a replay)
flock -w 600 9 || { echo "SOXL paper account busy for 10 min: skipping this run"; exit 0; }
echo "== $(date -u +%FT%TZ)"
.venv/bin/python scripts/fetch_yf.py --symbol SOXL --out data/SOXL_1h_rth.csv
# The playbook's champion once one exists, else the demo rule (scripts/paper_rule.py).
read -r RULE KIND < <(.venv/bin/python scripts/paper_rule.py)
echo "rule: $RULE ($KIND)"
.venv/bin/python live/run.py --data data/SOXL_1h_rth.csv --symbol SOXL --state reports/paper_state_SOXL.json --rule "$RULE" --once
