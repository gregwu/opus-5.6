#!/bin/bash
# Stops the Loyal llama-server started by start.sh. Uses the PID file and
# checks the PID really is llama-server before signalling it, so a stale PID
# file can never kill an unrelated process. SIGTERM first, SIGKILL after 30s.
# --quiet: say nothing when it is not running (used by start.sh).
set -uo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PID_FILE="$ROOT/logs/loyal-server.pid"
QUIET=false; [ "${1:-}" = "--quiet" ] && QUIET=true

if [ ! -f "$PID_FILE" ]; then
  $QUIET || echo "loyal: not running (no PID file at $PID_FILE)"
  exit 0
fi
PID="$(cat "$PID_FILE")"
if ! kill -0 "$PID" 2>/dev/null; then
  $QUIET || echo "loyal: not running (stale PID file for $PID removed)"
  rm -f "$PID_FILE"; exit 0
fi
if ! tr '\0' ' ' < "/proc/$PID/cmdline" | grep -q "llama-server.*--alias loyal"; then
  echo "loyal: PID $PID is not the Loyal llama-server; not touching it (PID file removed)" >&2
  rm -f "$PID_FILE"; exit 1
fi

kill -TERM "$PID"
for ((i = 0; i < 30; i++)); do
  kill -0 "$PID" 2>/dev/null || { rm -f "$PID_FILE"; echo "loyal: stopped PID $PID"; exit 0; }
  sleep 1
done
kill -KILL "$PID" 2>/dev/null
rm -f "$PID_FILE"
echo "loyal: PID $PID did not exit after 30s; killed"
