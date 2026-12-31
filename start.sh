#!/bin/bash
# Run the whole project from your Mac's Terminal with: bash start.sh
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  echo "Creating a local Python environment for SpaceIQ..."
  python3 -m venv .venv
fi
PY=.venv/bin/python
if ! cmp -s requirements.txt .venv/installed-requirements.txt; then
  echo "Installing Python packages. Internet is needed on the first run."
  "$PY" -m pip install --disable-pip-version-check -r requirements.txt
  cp requirements.txt .venv/installed-requirements.txt
fi
"$PY" first_look.py
"$PY" prepare.py
"$PY" model.py
echo "Opening SpaceIQ Portfolio on http://127.0.0.1:8503. Keep this window open. Press Control+C to stop."
exec "$PY" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8503
