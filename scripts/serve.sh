#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
RUN_DIR="$REPO_ROOT/.run"
PID_FILE="$RUN_DIR/requity.pid"
LOG_FILE="$RUN_DIR/requity.log"

FOREGROUND=false
for arg in "$@"; do
    case "$arg" in
        --foreground|-f)
            FOREGROUND=true
            ;;
        -h|--help)
            echo "Usage: $0 [--foreground|-f]"
            echo "Env: HOST (default 127.0.0.1), PORT (default 8000)"
            exit 0
            ;;
        *)
            echo "Unknown option: $arg" >&2
            exit 1
            ;;
    esac
done

if [[ "$FOREGROUND" == true ]]; then
    echo "Starting requity API in foreground on http://${HOST}:${PORT}..."
    exec uv run uvicorn requity.api:app --host "$HOST" --port "$PORT" --reload
fi

mkdir -p "$RUN_DIR"

if [[ -f "$PID_FILE" ]]; then
    existing_pid="$(cat "$PID_FILE")"
    if [[ -n "$existing_pid" ]] && kill -0 "$existing_pid" 2>/dev/null; then
        echo "requity API is already running (PID $existing_pid)."
        exit 0
    fi
    rm -f "$PID_FILE"
fi

echo "Starting requity API in background on http://${HOST}:${PORT}..."
nohup uv run uvicorn requity.api:app --host "$HOST" --port "$PORT" >"$LOG_FILE" 2>&1 &
pid=$!
echo "$pid" >"$PID_FILE"

for _ in {1..40}; do
    if ! kill -0 "$pid" 2>/dev/null; then
        echo "requity API exited unexpectedly. Recent logs:" >&2
        tail -n 20 "$LOG_FILE" >&2 || true
        rm -f "$PID_FILE"
        exit 1
    fi
    if curl -fsS "http://${HOST}:${PORT}/health" >/dev/null 2>&1; then
        echo "requity API is healthy (PID $pid, log: $LOG_FILE)."
        exit 0
    fi
    sleep 0.25
done

echo "Timed out waiting for /health. Check logs at $LOG_FILE." >&2
exit 1
