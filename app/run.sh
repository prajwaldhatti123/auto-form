#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -x ".venv/bin/python" ]; then
  echo "Environment not set up yet. Running ./setup.sh..."
  ./setup.sh
fi

HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"

args=(auto_form.main:app --host "$HOST" --port "$PORT")
if [ "${RELOAD:-1}" != "0" ]; then
  args+=(--reload)
fi

echo "Auto Form app: http://${HOST}:${PORT}"
echo "Demo form:     http://${HOST}:${PORT}/demo"
echo "API docs:      http://${HOST}:${PORT}/docs"

exec uv run uvicorn "${args[@]}"
