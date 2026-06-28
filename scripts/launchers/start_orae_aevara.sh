#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

echo
echo "Starting Orae Aevara..."
echo

if [[ -f "$ROOT/runtime/venv/bin/python" && -f "$ROOT/launcher/orae_aevara_launcher.py" ]]; then
  exec "$ROOT/runtime/venv/bin/python" "$ROOT/launcher/orae_aevara_launcher.py" start "$@"
fi

if [[ -f "$ROOT/OraeAevara.sh" ]]; then
  exec "$ROOT/OraeAevara.sh" "$@"
fi

if command -v poetry >/dev/null 2>&1; then
  exec poetry run python scripts/orae_aevara_launcher.py start "$@"
fi

if command -v python3 >/dev/null 2>&1; then
  exec python3 scripts/orae_aevara_launcher.py start "$@"
fi

echo "error: install Poetry (https://python-poetry.org/) or use a packaged Linux build."
exit 1
