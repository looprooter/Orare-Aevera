#!/usr/bin/env python3
"""
Phase 20.6 — assemble the OraeAevara distributable runtime package.

Copies only runtime assets from the repository into a self-contained layout.
Developer tooling (Poetry, Node, tests, certification) stays outside the package.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "calendar_v1-1-1"
PRODUCT_VERSION = "1.0.1"

CALENDAR_IGNORE = {
    "__pycache__",
    ".pytest_cache",
    "validation",
    "_archive",
    "calendar_v1-1-12",
}
COSMOLOGY_IGNORE = {"__pycache__", ".pytest_cache"}
DATA_IGNORE = {"__pycache__", ".pytest_cache"}


def _ignore_factory(skip_names: set[str]):
    def _ignore(_path: str, names: list[str]) -> set[str]:
        return {name for name in names if name in skip_names}

    return _ignore


def _copy_tree(src: Path, dest: Path, *, ignore: set[str] | None = None) -> None:
    if not src.is_dir():
        raise FileNotFoundError(src)
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest, ignore=_ignore_factory(ignore or set()))


def _copy_file(src: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)


def _ensure_embedded_python(dest: Path, *, force_embedded: bool) -> None:
    embedded_src = ROOT / "embedded_python"
    if not embedded_src.is_dir() or not (embedded_src / "python.exe").is_file():
        print("Embedded Python missing — building...")
        cmd = [sys.executable, str(ROOT / "scripts" / "build_embedded_python.py"), "--output-dir", str(embedded_src)]
        if force_embedded:
            cmd.append("--force")
        subprocess.run(cmd, check=True, cwd=ROOT)
    _copy_tree(embedded_src, dest)


def _ensure_static_frontend(package_root: Path) -> None:
    frontend_dist = package_root / "frontend" / "dist"
    src = ROOT / "frontend" / "dist"
    if not src.is_dir() or not (src / "index.html").is_file():
        raise FileNotFoundError(
            "Static frontend export missing. Run: poetry run python scripts/build_static_frontend.py"
        )
    _copy_tree(src, frontend_dist)


def _mirror_artifacts(package_root: Path) -> None:
    """Top-level artifacts/ mirror for packaging manifest (runtime reads CALENDAR path)."""
    src_root = package_root / "runtime" / "CALENDAR" / "models" / "artifacts"
    dest_root = package_root / "artifacts"
    if dest_root.exists():
        shutil.rmtree(dest_root)
    dest_root.mkdir(parents=True)
    _copy_file(src_root / "registry.json", dest_root / "registry.json")
    _copy_tree(src_root / ARTIFACT_ID, dest_root / ARTIFACT_ID)


def _write_entrypoints(package_root: Path) -> None:
    bat = f"""@echo off
setlocal EnableExtensions
title Orae Aevara v{PRODUCT_VERSION}
cd /d "%~dp0"

echo.
echo Starting Orae Aevara...
echo.

"runtime\\python\\python.exe" "launcher\\orae_aevara_launcher.py" start %*
set EXITCODE=%ERRORLEVEL%
if not "%EXITCODE%"=="0" pause
exit /b %EXITCODE%
"""
    stop_bat = f"""@echo off
setlocal EnableExtensions
cd /d "%~dp0"
"runtime\\python\\python.exe" "launcher\\orae_aevara_launcher.py" stop
pause
"""
    (package_root / "OraeAevara.bat").write_text(bat, encoding="utf-8")
    (package_root / "stop_orae_aevara.bat").write_text(stop_bat, encoding="utf-8")

    sh = f"""#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
exec runtime/python/bin/python3 launcher/orae_aevara_launcher.py start "$@"
"""
    stop_sh = """#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
exec runtime/python/bin/python3 launcher/orae_aevara_launcher.py stop
"""
    (package_root / "OraeAevara.sh").write_text(sh, encoding="utf-8")
    (package_root / "stop_orae_aevara.sh").write_text(stop_sh, encoding="utf-8")

    _try_build_product_exe(package_root)


def _try_build_product_exe(package_root: Path) -> None:
    """Build OraeAevara.exe with product metadata (Phase 20.7)."""
    if sys.platform != "win32":
        return
    ico = ROOT / "packaging" / "windows" / "OraeAevara.ico"
    if not ico.is_file():
        try:
            subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "build_app_icon_ico.py")],
                check=True,
                cwd=ROOT,
                capture_output=True,
            )
        except (FileNotFoundError, subprocess.CalledProcessError):
            return
    try:
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build_orae_aevara_exe.py"),
                "--output",
                str(package_root / "OraeAevara.exe"),
            ],
            check=True,
            cwd=ROOT,
            capture_output=True,
        )
        print("Built product executable: OraeAevara.exe")
    except (FileNotFoundError, subprocess.CalledProcessError):
        pass


def _write_manifest(package_root: Path) -> None:
    manifest = {
        "manifest_version": "2",
        "product": {
            "name": "Orae Aevara",
            "version": PRODUCT_VERSION,
            "entrypoint_windows": "OraeAevara.bat",
            "entrypoint_windows_exe": "OraeAevara.exe",
            "entrypoint_unix": "OraeAevara.sh",
        },
        "phase": "20.6",
        "runtime": {
            "python": "runtime/python",
            "api_module": "api.server:app",
            "artifact_id": ARTIFACT_ID,
            "calendar_mode": "artifact",
            "frontend": "frontend/dist",
        },
        "requires_at_runtime": ["embedded_python"],
        "not_required_at_runtime": ["poetry", "pip", "node", "npm", "npx", "expo", "metro"],
    }
    (package_root / "runtime_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )


def build_package(*, output_dir: Path, force_embedded: bool) -> Path:
    package_root = output_dir.resolve()
    if package_root.exists():
        shutil.rmtree(package_root)
    package_root.mkdir(parents=True)

    runtime = package_root / "runtime"
    runtime.mkdir()
    (package_root / "launcher").mkdir()
    (package_root / "logs").mkdir()
    (package_root / "user").mkdir()
    (package_root / "frontend").mkdir()

    print("Copying embedded Python...")
    _ensure_embedded_python(runtime / "python", force_embedded=force_embedded)

    print("Copying API and runtime source...")
    _copy_tree(ROOT / "api", runtime / "api")
    _copy_tree(ROOT / "COSMOLOGY", runtime / "COSMOLOGY", ignore=COSMOLOGY_IGNORE)
    _copy_tree(ROOT / "CALENDAR", runtime / "CALENDAR", ignore=CALENDAR_IGNORE)
    _copy_tree(ROOT / "CALENDAR_UI_GRID_ADAPTER", runtime / "CALENDAR_UI_GRID_ADAPTER")
    data_root = runtime / "DATA"
    data_root.mkdir(parents=True, exist_ok=True)
    _copy_file(ROOT / "DATA" / "__init__.py", data_root / "__init__.py")
    _copy_file(ROOT / "DATA" / "paths.py", data_root / "paths.py")
    _copy_tree(ROOT / "DATA" / "reference" / "elp82b", data_root / "reference" / "elp82b", ignore=DATA_IGNORE)

    print("Copying static frontend...")
    _ensure_static_frontend(package_root)

    print("Copying launcher...")
    _copy_file(ROOT / "scripts" / "orae_aevara_launcher.py", package_root / "launcher" / "orae_aevara_launcher.py")
    _copy_file(ROOT / "scripts" / "runtime_layout.py", package_root / "launcher" / "runtime_layout.py")

    print("Mirroring artifacts manifest layout...")
    _mirror_artifacts(package_root)

    _write_entrypoints(package_root)
    _write_manifest(package_root)

    if (ROOT / "README_FIRST_RUN.md").is_file():
        _copy_file(ROOT / "README_FIRST_RUN.md", package_root / "README_FIRST_RUN.md")

    print(f"\nOrae Aevara package ready: {package_root}")
    return package_root


def main() -> int:
    parser = argparse.ArgumentParser(description="Build OraeAevara distributable package")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "dist" / "OraeAevara",
        help="Package output directory (default: dist/OraeAevara)",
    )
    parser.add_argument("--force-embedded", action="store_true", help="Rebuild embedded Python")
    args = parser.parse_args()
    build_package(output_dir=args.output_dir, force_embedded=args.force_embedded)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
