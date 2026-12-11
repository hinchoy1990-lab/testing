#!/bin/sh
# Start the party game on this computer. Phones on the same Wi-Fi can join.
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
if [ ! -d .venv ]; then
  "$PY" -m venv .venv
  .venv/bin/pip install -r requirements.txt
fi
exec .venv/bin/python server.py "$@"
