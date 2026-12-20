#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required but was not found." >&2
  echo "Install it from https://docs.astral.sh/uv/getting-started/installation/ and run this script again." >&2
  exit 1
fi

uv sync
uv run python scripts/export_openapi.py

echo "Backend ready. Start it with ./run.sh"
