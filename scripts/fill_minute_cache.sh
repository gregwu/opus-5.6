#!/usr/bin/env bash
# scripts/fill_minute_cache.sh: fill rustish's minute-bar cache (SIP fills + IEX signals) for every intraday idea
# the desk tests, so desk_export runs (practice and the exam) stop skipping missing symbol-months.
#
#   scripts/fill_minute_cache.sh                      # the exam window: 2026-11-01 .. yesterday
#   scripts/fill_minute_cache.sh 2024-04-01 2026-10-31   # practice gaps too (much bigger: hours, many requests)
#   scripts/fill_minute_cache.sh 2022-03-01 2026-12-27 SOXX   # only these symbols (comma-separated), e.g. a team's data request
# The desk manager runs the first form nightly (scripts/desk_schedule.py, job minute_cache, 01:30 UTC Tue-Sat), so the
# exam window's newest session is cached before any exam run reads it offline.
#
# Keys: DATABASE_URL and the PAPER Alpaca keys (market data only; they can't trade real money) from the desk's private
# file ~/.config/opus-desk/desk.env (mode 600, outside every repo and agent sandbox). Only those, PATH and the cache
# folder reach desk_export, in a cleared environment. Agents never run this.
# desk_export --prefetch-only only downloads bars into rustish's cache (data/alpaca_1m, data/alpaca_1m_iex):
# market data, no orders, no simulation, no trade list. It loads each lab spec's universe (gappers per day from the
# DB, the liquid list, SOXL), so the cache gets exactly the symbols and months the desk's runs will read.
# Safe to stop and re-run: months already cached are skipped.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DESK_ENV="${DESK_ENV:-$HOME/.config/opus-desk/desk.env}"
BIN="${DESK_EXPORT:-/home/greg/git/rustish-desk-export/trading-platform/target/release/desk_export}"
CACHE="${DESK_BAR_CACHE:-/home/greg/git/rustish/trading-platform/data/alpaca_1m}"
FROM="${1:-2026-11-01}"
TO="${2:-$(date -u -d yesterday +%F)}"
SYMBOLS="${3:-}"
[ -z "$SYMBOLS" ] || [[ "$SYMBOLS" =~ ^[A-Z][A-Z0-9.,-]*$ ]] || { echo "symbols must look like SOXX or SOXX,SMH" >&2; exit 1; }

val() {  # val FILE NAME: the value of NAME= in FILE (last one wins), quotes stripped; nothing else is read out
  sed -n "s/^\(export \)\{0,1\}$2=//p" "$1" 2>/dev/null | tail -1 | sed "s/^[\"']//; s/[\"']\$//"
}
[ -x "$BIN" ] || { echo "desk_export not built: $BIN" >&2; exit 1; }
[ -r "$DESK_ENV" ] || { echo "missing $DESK_ENV" >&2; exit 1; }
DB="$(val "$DESK_ENV" DATABASE_URL)"
[ -n "$DB" ] || { echo "no DATABASE_URL in $DESK_ENV" >&2; exit 1; }
KEYS=()
for k in ALPACA_API_KEY_PAPER ALPACA_SECRET_KEY_PAPER; do   # paper keys only, never live ones
  v="$(val "$DESK_ENV" "$k")"
  [ -n "$v" ] && KEYS+=("$k=$v")
done
[ "${#KEYS[@]}" -eq 2 ] || { echo "no paper Alpaca keys in $DESK_ENV" >&2; exit 1; }

# while this runs, the desk manager postpones intraday (engine) scoring: a half-filled cache would skew results
LOCK="$ROOT/logs/minute_cache_fill.lock"
# one fill at a time (two would write the same cache files): skip if another holds the lock with a live pid
exec 8>"$LOCK.flock"
other="$(cat "$LOCK" 2>/dev/null || true)"
if ! flock -n 8 || { [ -n "$other" ] && kill -0 "$other" 2>/dev/null; }; then
  echo "== $(date -u +%FT%TZ) fill_minute_cache $FROM .. $TO: another fill is running (pid ${other:-?}): skipped"
  exit 0
fi
echo $$ > "$LOCK"
trap 'rm -f "$LOCK"' EXIT
echo "== $(date -u +%FT%TZ) fill_minute_cache $FROM .. $TO${SYMBOLS:+ for $SYMBOLS}"

# every intraday idea the desk can import: frozen copies on the desk first, then the rest of rustish's lab
mapfile -t JOBS < <(cd "$ROOT" && .venv/bin/python - <<'EOF'
import glob, os, re, sys
sys.path.insert(0, "scripts")
import import_rustish as R
seen = set()
for card in sorted(glob.glob("ideas/*.md")):          # specs already on the desk, with their card's universe
    m = re.search(r"rustish engine:\s*(backtests/engine_specs/\S+\.json),\s*universe\s+(\S+)", open(card).read())
    if m:
        seen.add(open(m.group(1), "rb").read())
        print(f"{os.path.abspath(m.group(1))}\t{m.group(2)}")
ok, _ = R.candidates()
for c in ok:
    if c.get("engine") and open(c["src"], "rb").read() not in seen:
        print(f"{c['src']}\t{c['universe']}")
EOF
)
if [ -n "$SYMBOLS" ]; then   # any engine spec loads the universe's bars; with --prefetch-only nothing is simulated
  JOBS=("${JOBS[0]%%$'\t'*}"$'\t'"$SYMBOLS")
fi
echo "filling $FROM .. $TO for ${#JOBS[@]} specs (cache: $CACHE)"
for job in "${JOBS[@]}"; do
  spec="${job%%$'\t'*}"; uni="${job##*$'\t'}"
  printf -- "-- %-50s %-8s " "$(basename "$spec")" "$uni"
  env -i PATH=/usr/bin:/bin HOME="$HOME" DATABASE_URL="$DB" BAR_CACHE_DIR="$CACHE" "${KEYS[@]}" \
    "$BIN" --spec "$spec" --universe "$uni" --from "$FROM" --to "$TO" --prefetch-only 2>/tmp/fill_minute_cache.err \
    | tail -1 || { echo "FAILED: $(tail -1 /tmp/fill_minute_cache.err)"; }
done
echo "done. The desk's next engine runs read the filled months; 'missing_symbol_months' in their trial notes shows what is still absent."
