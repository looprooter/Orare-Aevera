#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
export ORAE_PRODUCT_RUNTIME=release
export ORAE_UI_MODE=tauri
export ORAE_PACKAGE_ROOT="$(pwd)"
exec ./tauri/{UNIX_BIN_NAME} "$@"
