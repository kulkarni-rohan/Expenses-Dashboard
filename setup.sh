#!/bin/bash
# One-time setup on any Mac: Python 3.12 venv + all requirements.
# Usage: bash setup.sh   (then: source .venv/bin/activate && python app.py)
set -e
cd "$(dirname "$0")"
if ! command -v uv >/dev/null 2>&1; then
  echo "uv is missing. Install it first: brew install uv"
  exit 1
fi
uv python install 3.12
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -r requirements.txt
echo "Done. Run: source .venv/bin/activate && python app.py"
echo "Then open http://localhost:5001"
