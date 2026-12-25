#!/usr/bin/env bash
# scripts/nightly_refresh.sh: refresh the research data every weekday night. No model call, no orders.
#
#   scripts/nightly_refresh.sh
#
# Each step writes to a temp file first and replaces the real file only when the new one has at least as
# many rows (a failed or truncated download never shrinks the history). Steps are independent: one failure
# is logged and the rest still run; the exit code is the number of failed steps.
#   ETHUSDT 1h        Binance public mirror, no key            -> data/ETHUSDT_1h.csv
#   ETHUSDT funding   Binance monthly archive, no key          -> data/ETHUSDT_1h_funding.csv
#   SOXL + SOXX 1d    yfinance, no key                         -> data/SOXL_SOXX_1d.csv
#   minute bars       your TimescaleDB, read-only; DATABASE_URL from ~/.config/opus-desk/desk.env (else .env) -> data/minute/
#   S&P 500 daily     same DB, today's members (data/sp500_members.csv)  -> data/sp500_daily.csv (desk manager panel rules)
#   SOXL 30m          rustish's SIP minute cache, read-only            -> data/SOXL_30m_rth.csv (double_rsi)
# Run by the desk manager (scripts/desk_schedule.py), times in UTC. 22:15 UTC = after the US close and the 21:30 Coach:
#   15 22 * * 1-5 /home/greg/git/opus-5.6/scripts/nightly_refresh.sh >> /home/greg/git/opus-5.6/logs/nightly_refresh.log 2>&1
set -uo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
exec 9>logs/nightly_refresh.lock
flock -n 9 || { echo "== $(date -u +%FT%TZ) another refresh is running: skipped"; exit 0; }
echo "== $(date -u +%FT%TZ) nightly refresh"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
FAILED=0

rows() { [ -f "$1" ] && $PY -c 'import sys,pandas as pd; print(len(pd.read_csv(sys.argv[1])))' "$1" || echo 0; }
swap() {  # swap <new> <real>
  local new old; new=$(rows "$1"); old=$(rows "$2")
  if [ "$new" -ge "$old" ] && [ "$new" -gt 0 ]; then mv "$1" "$2"; echo "   $2: $old -> $new rows"
  else echo "   $2: KEPT ($new new rows < $old old rows)"; return 1; fi
}
DESK_ENV="${DESK_ENV:-$HOME/.config/opus-desk/desk.env}"
db_url() {  # the desk's private env file (outside the repo), else the DATABASE_URL line of .env; nothing else read
  local f
  for f in "$DESK_ENV" .env; do
    sed -n 's/^\(export \)\{0,1\}DATABASE_URL=//p' "$f" 2>/dev/null | head -1 | sed "s/^[\"']//; s/[\"']\$//" | grep . && return 0
  done
  return 0
}
step() { echo "-- $1"; shift; if "$@"; then :; else echo "   FAILED: $*"; FAILED=$((FAILED+1)); fi; }

eth() {
  $PY scripts/fetch_data.py --symbol ETHUSDT --interval 1h --start 2024-09-01 \
    --url https://data-api.binance.vision/api/v3/klines --out "$TMP/eth.csv" >"$TMP/eth.log" 2>&1 \
    || { tail -3 "$TMP/eth.log"; return 1; }
  swap "$TMP/eth.csv" data/ETHUSDT_1h.csv
}
funding() {
  $PY scripts/fetch_funding.py --symbol ETHUSDT --prices data/ETHUSDT_1h.csv --start 2024-09 \
    --out "$TMP/fund.csv" >"$TMP/fund.log" 2>&1 || { tail -3 "$TMP/fund.log"; return 1; }
  swap "$TMP/fund.csv" data/ETHUSDT_1h_funding.csv
}
daily() {
  $PY scripts/fetch_daily.py --out "$TMP/daily.csv" >"$TMP/daily.log" 2>&1 || { tail -3 "$TMP/daily.log"; return 1; }
  swap "$TMP/daily.csv" data/SOXL_SOXX_1d.csv
}
minute() {
  local url
  url="$(db_url)"
  [ -n "$url" ] || { echo "   no DATABASE_URL in $DESK_ENV or .env"; return 1; }
  mkdir -p "$TMP/minute"
  DATABASE_URL="$url" $PY scripts/fetch_minute_db.py --from 2026-08-01 --top 20 --rank-month 2026-10 \
    --out "$TMP/minute" >"$TMP/minute.log" 2>&1 || { tail -3 "$TMP/minute.log" | grep -v -i postgres; return 1; }
  mkdir -p data/minute
  local f bad=0 n=0
  for f in "$TMP"/minute/*.csv; do
    [ -e "$f" ] || continue
    n=$((n+1)); swap "$f" "data/minute/$(basename "$f")" >/dev/null || { echo "   KEPT $(basename "$f")"; bad=1; }
  done
  echo "   data/minute: $n symbols fetched"
  [ "$n" -gt 0 ] || bad=1
  return $bad
}

sp500() {
  local url
  url="$(db_url)"
  [ -n "$url" ] || { echo "   no DATABASE_URL in $DESK_ENV or .env"; return 1; }
  DATABASE_URL="$url" $PY scripts/fetch_sp500_daily.py --out "$TMP/sp500.csv" >"$TMP/sp500.log" 2>&1 \
    || { tail -2 "$TMP/sp500.log" | grep -v -i postgres; return 1; }
  swap "$TMP/sp500.csv" data/sp500_daily.csv
}

soxl30() {  # rustish's SIP minute cache (read only), filled by rustish itself; no keys, no network here
  $PY scripts/build_rth_bars.py SOXL 30 --out "$TMP/soxl30.csv" >"$TMP/soxl30.log" 2>&1 || { tail -2 "$TMP/soxl30.log"; return 1; }
  swap "$TMP/soxl30.csv" data/SOXL_30m_rth.csv
}

step "ETHUSDT 1h" eth
step "ETHUSDT funding" funding
step "SOXL + SOXX daily" daily
step "minute bars (DB)" minute
step "S&P 500 daily (DB)" sp500
step "SOXL 30m (rustish cache)" soxl30
echo "== done: $FAILED step(s) failed"
exit "$FAILED"
