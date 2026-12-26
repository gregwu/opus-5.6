#!/usr/bin/env bash
# scripts/scout_weekly.sh: the weekly Scout on the LOCAL model, with web search through self-hosted Firecrawl. PAPER ONLY.
#
#   scripts/scout_weekly.sh            # weekly: what moved the markets (the schedule, Sunday)
#   scripts/scout_weekly.sh improve    # answer reports/rejection_study.md (the desk manager, when idle)
#
# 1. runs the Scout role via scripts/local_agent.sh with LOCAL_AGENT_WEB=1:
#    web_search / web_extract go through Firecrawl (127.0.0.1:3002) from the Hermes process, with Hermes's
#    private-address block pinned on. No shell (toolsets file,web), and the data/ CSVs are left out of the sandbox:
#    the Scout must not mine recent prices, which are the exam. File tools work in the --network=none sandbox, no .env
# 2. copies back ONLY new idea cards, ideas/<name>.md (scripts/apply_allowlist.py --role scout: at most 5,
#    template fields only, a source link required, results must say 'not tested'). Nothing else comes back.
# A card is an idea, not a result: the Quant codes and backtests it, and the Skeptic reviews it, later.
# No Claude API: the model is local vLLM. Run by the desk manager (scripts/desk_schedule.py), times in UTC. Sunday 14:00 UTC:
#   0 14 * * 0 PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin /home/greg/git/opus-5.6/scripts/scout_weekly.sh >> /home/greg/git/opus-5.6/logs/scout_weekly.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
MODE="${1:-weekly}"   # weekly: what moved the markets; improve: answer reports/rejection_study.md (the desk manager)
echo "== $(date -u +%FT%TZ) $MODE scout"

CARD="   The file holds ONLY a '# Idea card' title line and these '- **Field:** value' lines (no notes, quotes or other lines):
   - **Rule (ONE sentence):** a mechanical rule using only data from BEFORE the bar it trades
   - **Rule name:** <rule_name>  (the same as the file name)
   - **Shape:** trend or snap-back
   - **Who is forced to trade:**
   - **Data that tests it:** a file named in data/FILES.txt, or 'needs new data: <what>'
   - **Sources:** the URLs you actually read
   - **Caveats:**
   - **Trial #:** not tested
   - **Practice:** not tested
   - **Exam (after 2026-11-01):** not tested
   - **Skeptic verdict:** not tested"

if [ "$MODE" = "improve" ]; then
TASK="Improvement hunt. Every idea this desk has tested so far was REJECTED; reports/rejection_study.md measures why
(plain code, practice period only). Your job: propose NEW ideas that answer those findings.
1. Read reports/rejection_study.md first, then playbook.md, lessons.md and every card in ideas/ (skip anything already there).
2. Pick the findings that matter most (e.g. no edge before costs, many ideas trading the same events, stops inside the
   noise, a side or time window that is less bad) and, for each idea, state the REASON it should work: who is FORCED to
   trade (index rebalances, ETF creations/redemptions, option expiry and dealer hedging, funding resets, liquidations,
   scheduled data, lock-up expiries) and why that leaves money on the table. Use web_search / web_extract to find
   evidence for that mechanism (papers, exchange or index-provider documents). Cite every URL you read.
   BUDGET: at most 6 web_search and 6 web_extract calls in total. Write each card as soon as you have its sources.
3. NOT allowed: a parameter tweak or filter added to a rejected idea (that re-tests the same events and only raises the
   luck bar), any number you computed yourself, any price data (you have none: recent prices are the EXAM).
4. Use write_file to save at most 3 NEW idea cards, ideas/<rule_name>.md (lowercase letters, digits, _). In Caveats,
   name the study finding the idea answers. Write the first card by your 15th step.
$CARD
5. Do not backtest, do not log trials, do not predict prices, do not edit any other file."
else
TASK="Weekly idea hunt for the markets this desk has data for: ETHUSDT (hourly prices and funding rates, Binance)
and SOXL / SOXX (US semiconductor ETFs: hourly, daily and minute bars).
1. Read playbook.md, lessons.md and every card in ideas/ first. Skip any idea already there or already killed.
2. Use web_search and web_extract to find what moved these markets in the last 7 days and WHO was forced to trade
   (funding resets, liquidations, ETF rebalances, option expiries, index changes, scheduled data). Cite every URL.
   BUDGET: at most 6 web_search and 6 web_extract calls in total (your context is small; pages are cut to 4000 chars).
   Keep notes short. Write each card AS SOON AS you have its idea and sources, then research the next one.
   You have NO price data and NO shell: never compute or quote your own statistics. Recent prices are the EXAM,
   and an idea mined from them would spoil it. Ideas come from the web sources and from who is forced to trade.
3. Use write_file to save at most 3 NEW idea cards, one file each, ideas/<rule_name>.md (rule_name: lowercase letters,
   digits, _). Write the first card by your 15th step; a card printed in your reply instead of saved is lost.
$CARD
4. Do not backtest, do not log trials, do not predict prices, do not edit any other file."
fi

SBFILE=$(mktemp)
trap 'rm -f "$SBFILE"' EXIT
set +e
LOCAL_AGENT_WEB=1 LOCAL_AGENT_TOOLS=file,web LOCAL_AGENT_NO_DATA=1 LOCAL_AGENT_SANDBOX_FILE="$SBFILE" MAX_TURNS="${MAX_TURNS:-30}" scripts/local_agent.sh scout "$TASK"
STATUS=$?
set -e
SANDBOX=$(cat "$SBFILE" 2>/dev/null || true)
if [ "$STATUS" -ne 0 ] || [ -z "$SANDBOX" ]; then echo "scout run failed (exit $STATUS): nothing applied"; exit 1; fi
echo "== allowlist"
$PY scripts/apply_allowlist.py --role scout "$SANDBOX"
$PY scripts/status_page.py >/dev/null 2>&1 || true
