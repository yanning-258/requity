#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

if ! command -v uv >/dev/null 2>&1; then
    echo "Error: uv is not installed. Install it from https://docs.astral.sh/uv/" >&2
    exit 1
fi

echo "Syncing Python environment with uv..."
uv sync

if [[ ! -f .env && -f .env.example ]]; then
    cp .env.example .env
    echo "Created .env from .env.example"
fi

echo "Environment ready."
