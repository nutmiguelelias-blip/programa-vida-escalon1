#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
HERE="$(cd "$(dirname "$0")" && pwd)"
PY=$(command -v python3 || command -v /opt/homebrew/bin/python3 || command -v /usr/local/bin/python3 || true)
if [ -z "$PY" ]; then
  osascript -e 'display alert "FLOW V.I.D.A." message "No se encontró python3. Instálalo con brew install python3."'
  exit 1
fi
exec "$PY" -B "$HERE/reproductor_flow.py" "$@"
