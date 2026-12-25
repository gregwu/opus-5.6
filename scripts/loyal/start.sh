#!/bin/bash
# Starts the Loyal 6GB model (ternary GGUF) on the patched llama.cpp build,
# serving an OpenAI-compatible API on 127.0.0.1 only. Detached, so it keeps
# running after the shell that started it exits.
#
# Doubles as a restart: if it is already running (per the PID file), it is
# stopped first via stop.sh.
#
# Loyal needs the PATCHED llama.cpp (commit 1f1e6cb plus
# runtime/llama-cpp-explicit-post.patch); stock llama.cpp and vLLM decode it
# wrongly. Use with the desk's agents:
#   VLLM_URL=http://127.0.0.1:8080/v1 VLLM_MODEL=loyal MODEL_CTX=65536 scripts/local_agent.sh coach "..."
#
# Overrides: LLAMA_DIR, LOYAL_MODEL, LOYAL_PORT, LOYAL_CTX, LOYAL_WAIT (seconds),
# LOYAL_THINK_BUDGET (max thinking tokens per reply, -1 = unlimited),
# LOYAL_THINK_MSG (injected when the budget runs out),
# LOYAL_EXTRA_ARGS (extra space-separated llama-server flags, no quoting).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
LLAMA_DIR="${LLAMA_DIR:-$HOME/llama.cpp-loyal}"
LOYAL_MODEL="${LOYAL_MODEL:-$HOME/models/loyal-6gb/loyal-6gb.gguf}"
LOYAL_PORT="${LOYAL_PORT:-8080}"
LOYAL_CTX="${LOYAL_CTX:-65536}"
LOYAL_WAIT="${LOYAL_WAIT:-300}"
PID_FILE="$ROOT/logs/loyal-server.pid"
LOG="$ROOT/logs/loyal-server.log"
BIN="$LLAMA_DIR/build/bin/llama-server"

[ -x "$BIN" ] || { echo "llama-server not found at $BIN (set LLAMA_DIR)" >&2; exit 1; }
[ -f "$LOYAL_MODEL" ] || { echo "model not found at $LOYAL_MODEL (set LOYAL_MODEL)" >&2; exit 1; }
mkdir -p "$ROOT/logs"

"$HERE/stop.sh" --quiet || true

if ss -ltn "sport = :$LOYAL_PORT" | grep -q LISTEN; then
  echo "port $LOYAL_PORT is already in use by a process this script did not start:" >&2
  ss -ltnp "sport = :$LOYAL_PORT" >&2 || true
  exit 1
fi

THINK=()
if [ "${LOYAL_THINK_BUDGET:--1}" != "-1" ]; then
  THINK=(--reasoning-budget "$LOYAL_THINK_BUDGET")
  [ -n "${LOYAL_THINK_MSG:-}" ] && THINK+=(--reasoning-budget-message "$LOYAL_THINK_MSG")
fi
read -r -a EXTRA <<< "${LOYAL_EXTRA_ARGS:-}"

# Sampling follows the model card (Qwen3.x thinking defaults).
cd "$LLAMA_DIR"
setsid nohup "$BIN" \
  --model "$LOYAL_MODEL" --alias loyal \
  --ctx-size "$LOYAL_CTX" --gpu-layers 99 --flash-attn on \
  --jinja --reasoning-format deepseek \
  --temp 1.0 --top-p 0.95 --top-k 20 --min-p 0 --presence-penalty 1.5 \
  --host 127.0.0.1 --port "$LOYAL_PORT" --parallel 1 \
  "${THINK[@]}" "${EXTRA[@]}" \
  >> "$LOG" 2>&1 < /dev/null &
PID=$!
echo "$PID" > "$PID_FILE"
echo "loyal: started PID $PID on 127.0.0.1:$LOYAL_PORT (log: $LOG); loading model..."

for ((i = 0; i < LOYAL_WAIT; i += 2)); do
  if ! kill -0 "$PID" 2>/dev/null; then
    rm -f "$PID_FILE"
    echo "loyal: server exited during startup; last log lines:" >&2
    tail -20 "$LOG" >&2
    exit 1
  fi
  if curl -fsS "http://127.0.0.1:$LOYAL_PORT/health" 2>/dev/null | grep -q '"ok"'; then
    echo "loyal: ready after ${i}s -> http://127.0.0.1:$LOYAL_PORT/v1 (model: loyal)"
    exit 0
  fi
  sleep 2
done
echo "loyal: not healthy after ${LOYAL_WAIT}s (still running as PID $PID); check $LOG" >&2
exit 1
