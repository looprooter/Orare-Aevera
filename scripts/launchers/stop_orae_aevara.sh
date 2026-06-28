#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

if [[ -f "$ROOT/runtime/venv/bin/python" && -f "$ROOT/launcher/orae_aevara_launcher.py" ]]; then
  exec "$ROOT/runtime/venv/bin/python" "$ROOT/launcher/orae_aevara_launcher.py" stop "$@"
fi

if [[ -f "$ROOT/stop_orae_aevara_packaged.sh" ]]; then
  exec "$ROOT/stop_orae_aevara_packaged.sh" "$@"
fi

if command -v poetry >/dev/null 2>&1; then
  exec poetry run python scripts/orae_aevara_launcher.py stop "$@"
fi

if command -v python3 >/dev/null 2>&1; then
  exec python3 scripts/orae_aevara_launcher.py stop "$@"
fi

echo "error: cannot locate launcher (Poetry, python3, or packaged runtime)."
exit 1
