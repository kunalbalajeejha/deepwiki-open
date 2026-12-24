#!/usr/bin/env bash
# Start the server on macOS or Linux. Another port: PORT=8002 scripts/start.sh
set -euo pipefail
cd "$(dirname "$0")/.."

[ -x api/.venv/bin/python ] && [ -f .env ] || { echo "Run scripts/setup.sh first."; exit 1; }
port="${PORT:-8001}"
export HF_HUB_OFFLINE=1   # the embedding model is in the repository
echo "Open http://127.0.0.1:$port/ui/   (Ctrl+C stops the server)"
# On a Mac, caffeinate stops idle sleep from stalling a long job.
awake=""
command -v caffeinate >/dev/null && awake="caffeinate -i"
exec $awake api/.venv/bin/python -m uvicorn api.main:app --host 127.0.0.1 --port "$port"
