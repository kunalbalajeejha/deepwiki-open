#!/usr/bin/env bash
# Index a folder and write its wiki. See scripts/index.sh --help
here="$(cd "$(dirname "$0")" && pwd)"
exec "$here/../api/.venv/bin/python" "$here/index.py" "$@"
