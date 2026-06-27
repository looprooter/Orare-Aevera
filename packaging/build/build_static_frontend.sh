#!/usr/bin/env sh
set -e
cd "$(dirname "$0")/../.."
poetry run python scripts/build_static_frontend.py "$@"
