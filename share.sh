#!/usr/bin/env bash
# Share the app with people on the same wifi: rebuilds the web app and the extension from the
# current code and serves both at http://<this machine>:8080. Run it again after any change;
# it replaces the copy it served before. Needs ./dev.sh (the API) running.
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SHARE_DIR="$ROOT_DIR/.share"
SITE_DIR="$SHARE_DIR/site"
PID_FILE="$SHARE_DIR/preview.pid"
API_PORT="${API_PORT:-8000}"
SHARE_PORT="${SHARE_PORT:-8080}"

detect_host() {
  if [ -n "${SHARE_HOST:-}" ]; then
    echo "$SHARE_HOST"
  elif command -v ipconfig >/dev/null 2>&1 && ipconfig getifaddr en0 >/dev/null 2>&1; then
    ipconfig getifaddr en0
  else
    hostname -I 2>/dev/null | awk '{print $1}'
  fi
}

for tool in curl zip unzip; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "$tool is required but was not found." >&2
    exit 1
  fi
done

HOST="$(detect_host)"
if [ -z "$HOST" ]; then
  echo "Could not find this machine's wifi address. Run again with SHARE_HOST=<address> ./share.sh" >&2
  exit 1
fi
BASE_URL="http://$HOST:$SHARE_PORT"

if ! curl -fsS "http://127.0.0.1:$API_PORT/api/v1/health" >/dev/null 2>&1; then
  echo "The app is not running on port $API_PORT. Start ./dev.sh first, then run ./share.sh." >&2
  exit 1
fi

# Stop the copy this script served last time; it serves files as they were when it started.
if [ -f "$PID_FILE" ]; then
  OLD_PID="$(cat "$PID_FILE")"
  if [ -n "$OLD_PID" ] && ps -p "$OLD_PID" -o command= 2>/dev/null | grep -q "vite preview"; then
    echo "Stopping the previous shared copy..."
    kill "$OLD_PID" 2>/dev/null || true
    for _ in 1 2 3 4 5 6 7 8 9 10; do
      ps -p "$OLD_PID" >/dev/null 2>&1 || break
      sleep 0.3
    done
  fi
  rm -f "$PID_FILE"
fi

if curl -s -o /dev/null --max-time 2 "$BASE_URL/"; then
  echo "Port $SHARE_PORT is in use by another program. Stop it or run with SHARE_PORT=<port>." >&2
  exit 1
fi

BUILD_ID="$(date +%Y%m%d-%H%M%S)"
mkdir -p "$SHARE_DIR"

echo "Building the web app..."
(cd "$ROOT_DIR/web" && npx vite build --outDir "$SITE_DIR" --emptyOutDir >"$SHARE_DIR/web-build.log" 2>&1) || {
  echo "Web build failed. See $SHARE_DIR/web-build.log" >&2
  exit 1
}

echo "Building the extension..."
(cd "$ROOT_DIR/extension" && WXT_BUILD_ID="$BUILD_ID" npx wxt build >"$SHARE_DIR/extension-build.log" 2>&1) || {
  echo "Extension build failed. See $SHARE_DIR/extension-build.log" >&2
  exit 1
}

rm -rf "$SHARE_DIR/auto-form-extension"
cp -R "$ROOT_DIR/extension/.output/chrome-mv3" "$SHARE_DIR/auto-form-extension"
(cd "$SHARE_DIR" && rm -f "$SITE_DIR/auto-form-extension.zip" && zip -qr "$SITE_DIR/auto-form-extension.zip" auto-form-extension)

INSTALL_COMMAND="curl -fsSL $BASE_URL/install-extension.sh | bash"

cat >"$SITE_DIR/extension-version.json" <<EOF
{"build": "$BUILD_ID", "installCommand": "$INSTALL_COMMAND"}
EOF

cat >"$SITE_DIR/install-extension.sh" <<EOF
#!/bin/bash
# Installs or updates the Auto Form extension in ~/auto-form-extension.
set -euo pipefail
DEST="\$HOME/auto-form-extension"
TMP="\$(mktemp -d)"
trap 'rm -rf "\$TMP"' EXIT
echo "Downloading Auto Form extension ($BUILD_ID)..."
curl -fsSL "$BASE_URL/auto-form-extension.zip" -o "\$TMP/extension.zip"
unzip -q "\$TMP/extension.zip" -d "\$TMP"
rm -rf "\$DEST"
mv "\$TMP/auto-form-extension" "\$DEST"
echo ""
echo "Done. The extension is in \$DEST"
echo ""
echo "Updating? Click 'Reload extension' in the Auto Form popup (or the reload icon in chrome://extensions)."
echo "First time? Open chrome://extensions, turn on Developer mode, click 'Load unpacked' and choose \$DEST"
EOF

cat >"$SITE_DIR/install.html" <<EOF
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Install the Auto Form extension</title>
<style>
  :root { color-scheme: light dark; font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif; }
  body { margin: 0; background: Canvas; color: CanvasText; }
  main { max-width: 640px; margin: 0 auto; padding: 32px 20px 48px; line-height: 1.6; }
  h1 { font-size: 24px; margin: 0 0 4px; }
  h2 { font-size: 17px; margin: 28px 0 8px; }
  p.lead { margin: 0 0 8px; opacity: .75; }
  ol { padding-left: 22px; }
  li { margin: 6px 0; }
  .command { display: flex; gap: 8px; align-items: stretch; margin: 6px 0; }
  code { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 13px; }
  .command code { flex: 1; min-width: 0; overflow-x: auto; white-space: nowrap; padding: 10px 12px; border: 1px solid color-mix(in srgb, CanvasText 20%, transparent); border-radius: 8px; }
  button { font: inherit; font-size: 14px; font-weight: 600; padding: 0 16px; border-radius: 8px; border: 1px solid #2457e6; background: #2457e6; color: #fff; cursor: pointer; }
  button:hover { background: #1b46c2; }
  button:focus-visible { outline: 3px solid #9db6ff; outline-offset: 2px; }
  a { color: #2f6bff; }
  .note { font-size: 14px; opacity: .8; }
</style>
</head>
<body>
<main>
  <h1>Auto Form extension</h1>
  <p class="lead">For Chrome on a Mac. Version $BUILD_ID.</p>

  <h2>Install or update</h2>
  <ol>
    <li>Open <strong>Terminal</strong> (press Cmd+Space, type Terminal, press Return).</li>
    <li>Paste this and press Return:
      <div class="command"><code id="cmd">$INSTALL_COMMAND</code><button type="button" id="copy">Copy</button></div>
    </li>
  </ol>

  <h2>First time only</h2>
  <ol>
    <li>In Chrome, open <code>chrome://extensions</code> and turn on <strong>Developer mode</strong> (top right).</li>
    <li>If an old Auto Form is listed, click <strong>Remove</strong> on it.</li>
    <li>Click <strong>Load unpacked</strong>, press Cmd+Shift+G, type <code>~/auto-form-extension</code> and choose that folder.</li>
    <li>Open the Auto Form popup, set the App URL to <code>$BASE_URL</code> and log in.</li>
  </ol>

  <h2>Later updates</h2>
  <p>When there is a new version, the popup says so. Run the same Terminal command, then click <strong>Reload extension</strong> in the popup.</p>

  <p class="note">Open the app: <a href="$BASE_URL">$BASE_URL</a></p>
</main>
<script>
  const button = document.getElementById('copy');
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(document.getElementById('cmd').textContent);
      button.textContent = 'Copied';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(document.getElementById('cmd'));
      getSelection().removeAllRanges();
      getSelection().addRange(range);
      button.textContent = 'Press Cmd+C';
    }
    setTimeout(() => { button.textContent = 'Copy'; }, 2000);
  });
</script>
</body>
</html>
EOF

echo ""
echo "Shared copy $BUILD_ID is ready:"
echo "  App:                $BASE_URL"
echo "  Extension install:  $BASE_URL/install.html"
echo ""
echo "Their popup shows an update notice when this copy is newer than theirs."
echo "Press Ctrl+C to stop sharing."

cd "$ROOT_DIR/web"
"$ROOT_DIR/web/node_modules/.bin/vite" preview --host "$HOST" --port "$SHARE_PORT" --strictPort --outDir "$SITE_DIR" &
PREVIEW_PID=$!
echo "$PREVIEW_PID" >"$PID_FILE"
trap 'kill "$PREVIEW_PID" 2>/dev/null || true; rm -f "$PID_FILE"' INT TERM
wait "$PREVIEW_PID" || true
rm -f "$PID_FILE"
