#!/usr/bin/env bash
# Phase 23 — build OraeAevara AppImage (Linux build host)
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
python3 scripts/build_linux_appimage.py "$@"
