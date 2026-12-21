#!/bin/sh
# Linux/macOS. Run in the repository root with project requirements and Node 22+ installed.
set -eu
test -z "$(printenv ORDERS_URL || true)" && test -z "$(printenv CHAT_KEY || true)" || exit 2
work=$(mktemp -d)
export STATE_DB="$work/state.sqlite3" PROFILE=local
python -m uvicorn server:app --host 127.0.0.1 --port 8176 --no-access-log --no-proxy-headers &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; rm -rf "$work"' EXIT
python preview.py "$work/preview.html"
python - <<'PY'
import time,urllib.request
for _ in range(120):
    try:
        urllib.request.urlopen("http://127.0.0.1:8176/healthz",timeout=1)
        break
    except OSError:
        time.sleep(.25)
else:
    raise SystemExit("Startup failed")
PY
kill -0 "$pid"
node tests/interface.cjs "$work/preview.html" --local
