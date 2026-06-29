#!/usr/bin/env python3
"""Phase 23 — build OraeAevara AppImage from Linux runtime package."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from linux_package_common import build_linux_package  # noqa: E402
from release.installer_config import load_installer_config  # noqa: E402

_config = load_installer_config()
APPIMAGE_NAME = _config.linux_appimage_name()
APPIMAGE_DIR = ROOT / "packaging" / "linux" / "appimage"
ICON_SRC = ROOT / "AstroApp" / "assets" / "images" / "icon.png"


def _write_desktop(appdir: Path) -> None:
    desktop = f"""[Desktop Entry]
Type=Application
Name=Orae Aevara
Comment=Deterministic Aevaran Observatory and Calendar
Exec=OraeAevara.sh
Icon=oraeaevara
Categories=Science;Education;
Terminal=true
StartupNotify=true
"""
    (appdir / "OraeAevara.desktop").write_text(desktop, encoding="utf-8")
    apps_dir = appdir / "usr" / "share" / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    (apps_dir / "org.oraeaevara.OraeAevara.desktop").write_text(desktop, encoding="utf-8")


def _write_apprun(appdir: Path) -> None:
    apprun = """#!/bin/bash
set -euo pipefail
HERE="$(dirname "$(readlink -f "${0}")")"
export ORAE_PRODUCT_RUNTIME=release
export ORAE_UI_MODE=tauri
export ORAE_PACKAGE_ROOT="$HERE/opt/OraeAevara"
cd "$HERE/opt/OraeAevara"
exec ./tauri/OraeAevara "$@"
"""
    path = appdir / "AppRun"
    path.write_text(apprun, encoding="utf-8")
    path.chmod(0o755)


def _copy_icon(appdir: Path) -> None:
    if not ICON_SRC.is_file():
        raise FileNotFoundError(f"Application icon missing: {ICON_SRC}")
    shutil.copy2(ICON_SRC, appdir / "oraeaevara.png")
    icon_dir = appdir / "usr" / "share" / "icons" / "hicolor" / "256x256" / "apps"
    icon_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ICON_SRC, icon_dir / "org.oraeaevara.OraeAevara.png")


def build_appimage(*, staging: Path, output_dir: Path, python_bin: str | None, desktop_stage: Path | None = None) -> Path:
    if sys.platform != "linux":
        print("warning: AppImage assembly is intended to run on Linux")

    package = build_linux_package(output_dir=staging, python_bin=python_bin, desktop_stage=desktop_stage)
    appdir = output_dir / "OraeAevara.AppDir"
    if appdir.exists():
        shutil.rmtree(appdir)
    appdir.mkdir(parents=True)

    opt = appdir / "opt" / "OraeAevara"
    shutil.copytree(package, opt)
    _write_apprun(appdir)
    _write_desktop(appdir)
    _copy_icon(appdir)

    output_dir.mkdir(parents=True, exist_ok=True)
    artifact = output_dir / APPIMAGE_NAME
    if artifact.exists():
        artifact.unlink()

    appimagetool = shutil.which("appimagetool") or shutil.which("appimagetool-x86_64.AppImage")
    if appimagetool:
        env = os.environ.copy()
        env.setdefault("ARCH", "x86_64")
        subprocess.run([appimagetool, str(appdir), str(artifact)], check=True, env=env)
        print(f"AppImage built: {artifact}")
        return artifact

    print("appimagetool not found — AppDir staged only.")
    print(f"  AppDir: {appdir}")
    print("  Install appimagetool, then run:")
    print(f"    ARCH=x86_64 appimagetool {appdir} {artifact}")
    return appdir


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Orae Aevara AppImage")
    parser.add_argument("--staging-dir", type=Path, default=ROOT / "dist" / "OraeAevara_linux_staging")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist" / "linux")
    parser.add_argument("--python", dest="python_bin", default=None)
    parser.add_argument(
        "--desktop-stage",
        type=Path,
        default=None,
        help="Pre-staged desktop-tauri tree (Linux host builds use desktop-tauri-linux)",
    )
    args = parser.parse_args()
    build_appimage(
        staging=args.staging_dir,
        output_dir=args.output_dir,
        python_bin=args.python_bin,
        desktop_stage=args.desktop_stage,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
