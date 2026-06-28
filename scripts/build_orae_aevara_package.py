#!/usr/bin/env python3
"""
Phase 26D.1 — assemble self-contained Orae Aevara desktop installer package.

Sealed layout (WASM + Tauri only — no api/, no Python engine, no npm at runtime):
  tauri/OraeAevara[.exe]
  frontend/dist/
  assets/engine.wasm + wasmManifest.json
  release/release_manifest.json + signature + wasm/
  OFFLINE_ONLY.flag
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from release.installer_seal import UNIX_BIN_NAME, WINDOWS_EXE_NAME, verify_installer_seal
from tauri_bundle import copy_desktop_tree_into

PRODUCT_VERSION = "1.0.1"


def _write_entrypoints(package_root: Path) -> None:
    if sys.platform == "win32":
        bat = f"""@echo off
setlocal EnableExtensions
title Orae Aevara v{PRODUCT_VERSION}
cd /d "%~dp0"

set ORAE_PRODUCT_RUNTIME=release
set ORAE_UI_MODE=tauri
set ORAE_PACKAGE_ROOT=%~dp0

echo.
echo Starting Orae Aevara (offline WASM desktop)...
echo.

start "" "%~dp0tauri\\{WINDOWS_EXE_NAME}"
exit /b 0
"""
        stop_bat = f"""@echo off
setlocal EnableExtensions
taskkill /IM {WINDOWS_EXE_NAME} /F >nul 2>&1
taskkill /IM orae-aevara.exe /F >nul 2>&1
echo Orae Aevara stopped.
pause
"""
        (package_root / "OraeAevara.bat").write_text(bat, encoding="utf-8")
        (package_root / "stop_orae_aevara.bat").write_text(stop_bat, encoding="utf-8")
    else:
        start_sh = f"""#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
export ORAE_PRODUCT_RUNTIME=release
export ORAE_UI_MODE=tauri
export ORAE_PACKAGE_ROOT="$(pwd)"
exec ./tauri/{UNIX_BIN_NAME} "$@"
"""
        stop_sh = """#!/usr/bin/env sh
set -e
pkill -x OraeAevara 2>/dev/null || true
pkill -x orae-aevara 2>/dev/null || true
echo Orae Aevara stopped.
"""
        (package_root / "OraeAevara.sh").write_text(start_sh, encoding="utf-8")
        (package_root / "stop_orae_aevara_packaged.sh").write_text(stop_sh, encoding="utf-8")
        for path in (package_root / "OraeAevara.sh", package_root / "stop_orae_aevara_packaged.sh"):
            path.chmod(0o755)


def build_package(*, output_dir: Path, force_embedded: bool = False) -> Path:
    del force_embedded  # legacy flag — sealed packages do not embed Python runtime

    package_root = output_dir.resolve()
    if package_root.exists():
        shutil.rmtree(package_root)
    package_root.mkdir(parents=True)

    (package_root / "logs").mkdir()
    (package_root / "user").mkdir()

    print("Staging self-contained desktop Tauri + WASM tree...")
    copy_desktop_tree_into(package_root)

    _write_entrypoints(package_root)

    if (ROOT / "README_FIRST_RUN.md").is_file():
        shutil.copy2(ROOT / "README_FIRST_RUN.md", package_root / "README_FIRST_RUN.md")

    errors = verify_installer_seal(package_root)
    if errors:
        raise RuntimeError(
            "Sealed desktop package verification failed:\n  " + "\n  ".join(errors)
        )

    print(f"\nOrae Aevara sealed package ready: {package_root}")
    return package_root


def main() -> int:
    parser = argparse.ArgumentParser(description="Build OraeAevara self-contained desktop package")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "dist" / "OraeAevara",
        help="Package output directory (default: dist/OraeAevara)",
    )
    parser.add_argument(
        "--force-embedded",
        action="store_true",
        help="ignored (legacy) — sealed packages no longer embed Python",
    )
    args = parser.parse_args()
    try:
        build_package(output_dir=args.output_dir, force_embedded=args.force_embedded)
    except Exception as exc:  # noqa: BLE001
        print(f"Package build failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
