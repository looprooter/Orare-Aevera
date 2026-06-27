#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo
echo "Starting Orae Aevara..."
echo

poetry run python scripts/orae_aevara_launcher.py start
