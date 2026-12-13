#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PID_FILE="$REPO_ROOT/.run/requity.pid"

if [[ ! -f "$PID_FILE" ]]; then
    echo "requity API is not running (no PID file)."
    exit 0
fi

pid="$(cat "$PID_FILE")"
if [[ -z "$pid" ]] || ! kill -0 "$pid" 2>/dev/null; then
    echo "requity API is not running (stale PID file removed)."
    rm -f "$PID_FILE"
    exit 0
fi

echo "Stopping requity API (PID $pid)..."
kill "$pid"

for _ in {1..20}; do
    if ! kill -0 "$pid" 2>/dev/null; then
        rm -f "$PID_FILE"
        echo "requity API stopped."
        exit 0
    fi
    sleep 0.25
done

echo "Process $pid did not exit gracefully; sending SIGKILL..."
kill -9 "$pid" 2>/dev/null || true
rm -f "$PID_FILE"
echo "requity API stopped."
