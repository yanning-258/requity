#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

MODE="${1:-all}"

run_lint() {
    echo "==> Running ruff check..."
    uv run ruff check .
}

run_type() {
    echo "==> Running mypy..."
    uv run mypy src tests
}

run_test() {
    echo "==> Running pytest..."
    uv run pytest
}

case "$MODE" in
    all)
        run_lint
        run_type
        run_test
        ;;
    lint)
        run_lint
        ;;
    type)
        run_type
        ;;
    test)
        run_test
        ;;
    schemas)
        echo "==> Exporting JSON schemas..."
        uv run python scripts/export_schemas.py
        ;;
    -h|--help|help)
        echo "Usage: $0 [all|lint|type|test|schemas]"
        ;;
    *)
        echo "Unknown target: $MODE" >&2
        echo "Usage: $0 [all|lint|type|test|schemas]" >&2
        exit 1
        ;;
esac
