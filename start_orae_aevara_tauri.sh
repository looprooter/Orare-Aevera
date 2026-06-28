#!/usr/bin/env bash
set -euo pipefail
export ORAE_UI_MODE=tauri
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$ROOT/start_orae_aevara.sh" "$@"
