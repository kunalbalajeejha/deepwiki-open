#!/usr/bin/env bash
# One-time setup on macOS or Linux: virtual environment, packages and .env.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ ! -x api/.venv/bin/python ]; then
  command -v python3.12 >/dev/null || { echo "Python 3.12 is needed: brew install python@3.12"; exit 1; }
  python3.12 -m venv api/.venv
fi
source api/.venv/bin/activate
python -m pip install --quiet poetry==2.0.1
(cd api && poetry install --only main)

if [ -f .env ]; then
  echo ".env is already there, so it was left as it is."
else
  cp scripts/env.template .env
  echo "Created .env. Put your endpoint and key in it."
fi
echo "Ready. Start the server with scripts/start.sh"
