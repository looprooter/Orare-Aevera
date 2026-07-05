#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

echo
echo "Orae Aevara - release build preflight"
echo

if command -v poetry >/dev/null 2>&1; then
  exec poetry run python scripts/preflight_release_build.py "$@"
fi

exec python3 scripts/preflight_release_build.py "$@"
