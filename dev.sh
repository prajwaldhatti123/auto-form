#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

# Local settings such as SARVAM_API_KEY live in .env (git-ignored). See .env.example.
if [ -f "$ROOT_DIR/.env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$ROOT_DIR/.env"
  set +a
fi

API_PORT="${API_PORT:-8000}"
WEB_PORT="${WEB_PORT:-5173}"
EXT_PORT="${EXT_PORT:-3010}"
LOG_DIR="${LOG_DIR:-$ROOT_DIR/.dev-logs}"

if ! command -v uv >/dev/null 2>&1; then
  echo "uv is required but was not found. Install it from https://docs.astral.sh/uv/getting-started/installation/" >&2
  exit 1
fi

if ! command -v npm >/dev/null 2>&1; then
  echo "npm is required but was not found." >&2
  exit 1
fi

if [ ! -x "app/.venv/bin/python" ]; then
  echo "Setting up the backend..."
  (cd app && ./setup.sh)
fi

if [ ! -d "web/node_modules" ]; then
  echo "Installing web dependencies..."
  npm --prefix web install
fi

if [ ! -d "extension/node_modules" ]; then
  echo "Installing extension dependencies..."
  npm --prefix extension install
fi

port_in_use() {
  ss -ltn "sport = :$1" 2>/dev/null | grep -q LISTEN
}

for port in "$API_PORT" "$WEB_PORT" "$EXT_PORT"; do
  if port_in_use "$port"; then
    echo "Port $port is already in use. Stop the existing server or set API_PORT, WEB_PORT, or EXT_PORT." >&2
    exit 1
  fi
done

mkdir -p "$LOG_DIR"
: > "$LOG_DIR/backend.log"
: > "$LOG_DIR/web.log"
: > "$LOG_DIR/extension.log"

PIDS=()

cleanup() {
  trap - EXIT INT TERM
  echo
  echo "Stopping dev servers..."
  for pid in "${PIDS[@]:-}"; do
    if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
      kill -- "-$pid" 2>/dev/null || kill "$pid" 2>/dev/null || true
    fi
  done
  wait 2>/dev/null || true
}

trap cleanup EXIT INT TERM

setsid env RELOAD="${RELOAD:-1}" HOST="${HOST:-127.0.0.1}" PORT="$API_PORT" ./app/run.sh \
  > "$LOG_DIR/backend.log" 2>&1 &
PIDS+=("$!")

setsid env API_PORT="$API_PORT" WEB_PORT="$WEB_PORT" npm --prefix web run dev -- \
  --port "$WEB_PORT" --strictPort > "$LOG_DIR/web.log" 2>&1 &
PIDS+=("$!")

setsid env WXT_NO_BROWSER=1 npm --prefix extension run dev -- --port "$EXT_PORT" \
  > "$LOG_DIR/extension.log" 2>&1 &
PIDS+=("$!")

echo "Auto Form dev servers are starting:"
echo "  Web app:    http://localhost:${WEB_PORT}"
echo "  Demo form:  http://localhost:${WEB_PORT}/demo"
echo "  API:        http://127.0.0.1:${API_PORT}"
echo "  API docs:   http://localhost:${WEB_PORT}/docs"
echo "  Extension:  WXT dev server on http://localhost:${EXT_PORT} (build: extension/.output/chrome-mv3-dev)"
echo "  Logs:       ${LOG_DIR}/"
echo "Press Ctrl+C to stop all three."

wait
