#!/bin/sh
set -eu
cd "$(dirname "$0")"
PYTHON=python3
if command -v python3.12 >/dev/null 2>&1; then PYTHON=python3.12; fi
"$PYTHON" -c 'import sys; assert sys.version_info[:2]==(3,12), "Install Python 3.12 first."'
if [ ! -x .venv/bin/python ]; then "$PYTHON" -m venv .venv; fi
.venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt
echo "Open http://127.0.0.1:8175/ when the server starts. Press Ctrl+C to stop."
exec .venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8175 --no-access-log --no-proxy-headers
