#!/usr/bin/env bash
# Phase 25.4 — Orae Aevara macOS native distribution (Tauri).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"

VERSION="1.0.1"
OUT_DIR="dist/OraeAevara_v${VERSION}_macos"

echo "Building Orae Aevara macOS distribution..."

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "error: macOS .app builds require Darwin (run on macOS)."
  exit 1
fi

if [[ ! -d "tauri" || ! -f "tauri/package.json" ]]; then
  echo "error: Tauri project not found at tauri/"
  exit 1
fi

for page in index.html observatory.html calendar.html; do
  if [[ ! -f "frontend/dist/${page}" ]]; then
    echo "error: missing frontend/dist/${page}"
    echo "       Run: poetry run python scripts/build_static_frontend.py --runtime-mode release"
    exit 1
  fi
done

export ORAE_PRODUCT_RUNTIME=release
export ORAE_PACKAGE_ROOT="${ROOT}"

if [[ ! -f "tauri/src-tauri/icons/icon.icns" ]]; then
  echo "Generating macOS icon.icns..."
  python3 scripts/generate_tauri_icons.py || {
    echo "warning: icon.icns missing — run generate_tauri_icons.py on macOS before release build"
  }
fi

cd tauri
echo "Installing Tauri CLI dependencies..."
npm install --no-audit --no-fund
echo "Running Tauri production build..."
npm run tauri:build
cd "$ROOT"

BUNDLE_MACOS="tauri/src-tauri/target/release/bundle/macos"
if ! compgen -G "${BUNDLE_MACOS}/*.app" > /dev/null; then
  echo "error: .app bundle not found under ${BUNDLE_MACOS}/"
  exit 1
fi

mkdir -p "${OUT_DIR}"
rm -rf "${OUT_DIR}/"*.app 2>/dev/null || true
cp -R "${BUNDLE_MACOS}/"*.app "${OUT_DIR}/"

DMG_DIR="tauri/src-tauri/target/release/bundle/dmg"
if compgen -G "${DMG_DIR}/"*.dmg > /dev/null; then
  rm -f "${OUT_DIR}/"*.dmg 2>/dev/null || true
  for dmg in "${DMG_DIR}/"*.dmg; do
    base="$(basename "${dmg}")"
    cp "${dmg}" "${OUT_DIR}/${base}"
  done
  echo "DMG copied to ${OUT_DIR}/"
else
  echo "note: no .dmg produced (Tauri bundler may skip DMG on this host)."
fi

echo "Verifying macOS bundle..."
python3 scripts/verify_macos_tauri_build.py "${OUT_DIR}"

echo "macOS build complete -> ${OUT_DIR}/"
