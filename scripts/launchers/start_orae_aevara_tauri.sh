#!/usr/bin/env bash
set -euo pipefail
export ORAE_UI_MODE=tauri
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$SCRIPT_DIR/start_orae_aevara.sh" "$@"
