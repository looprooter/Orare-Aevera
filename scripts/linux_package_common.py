"""
Phase 23 — shared Linux package assembly for AppImage and Flatpak builds.

Mirrors the Windows packaging philosophy: runtime source + pinned dependencies +
static UI + certified artifact. Linux uses a bundled venv instead of embedded CPython.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.installer_assets import embed_installer_assets, verify_embedded_assets
from release.installer_config import load_installer_config

_config = load_installer_config()
ARTIFACT_ID = _config.calendar_artifact_id
PRODUCT_VERSION = _config.version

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


def _ensure_static_frontend(package_root: Path) -> None:
    src = ROOT / "frontend" / "dist"
    dest = package_root / "frontend" / "dist"
    if not src.is_dir() or not (src / "index.html").is_file():
        raise FileNotFoundError(
            "Static frontend export missing. Run: poetry run python scripts/build_static_frontend.py"
        )
    _copy_tree(src, dest)


def _mirror_artifacts(package_root: Path) -> None:
    src_root = package_root / "runtime" / "CALENDAR" / "models" / "artifacts"
    dest_root = package_root / "artifacts"
    if dest_root.exists():
        shutil.rmtree(dest_root)
    dest_root.mkdir(parents=True)
    _copy_file(src_root / "registry.json", dest_root / "registry.json")
    _copy_tree(src_root / ARTIFACT_ID, dest_root / ARTIFACT_ID)


def _create_linux_venv(venv_dir: Path, *, python_bin: str | None = None) -> None:
    if venv_dir.exists():
        shutil.rmtree(venv_dir)
    python = python_bin or shutil.which("python3") or shutil.which("python")
    if not python:
        raise RuntimeError("python3 not found on PATH — required to build Linux package")
    subprocess.run([python, "-m", "venv", str(venv_dir)], check=True, cwd=ROOT)
    pip = venv_dir / "bin" / "pip"
    req = ROOT / "scripts" / "requirements-embedded.txt"
    subprocess.run(
        [str(pip), "install", "--upgrade", "pip"],
        check=True,
        cwd=ROOT,
    )
    subprocess.run(
        [str(pip), "install", "-r", str(req)],
        check=True,
        cwd=ROOT,
    )


def _write_unix_entrypoints(package_root: Path) -> None:
    start_sh = f"""#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
exec runtime/venv/bin/python launcher/orae_aevara_launcher.py start "$@"
"""
    stop_sh = """#!/usr/bin/env sh
set -e
cd "$(dirname "$0")"
exec runtime/venv/bin/python launcher/orae_aevara_launcher.py stop
"""
    (package_root / "OraeAevara.sh").write_text(start_sh, encoding="utf-8")
    (package_root / "stop_orae_aevara_packaged.sh").write_text(stop_sh, encoding="utf-8")
    for path in (package_root / "OraeAevara.sh", package_root / "stop_orae_aevara_packaged.sh"):
        path.chmod(0o755)


def _write_manifest(package_root: Path) -> None:
    manifest = {
        "manifest_version": "2",
        "product": {
            "name": "Orae Aevara",
            "version": PRODUCT_VERSION,
            "entrypoint_unix": "OraeAevara.sh",
        },
        "phase": "23",
        "platform": "linux",
        "runtime": {
            "python": "runtime/venv",
            "api_module": "api.server:app",
            "artifact_id": ARTIFACT_ID,
            "calendar_mode": "artifact",
            "frontend": "frontend/dist",
        },
        "requires_at_runtime": ["python3_venv"],
        "not_required_at_runtime": ["poetry", "pip", "node", "npm", "npx", "expo", "metro"],
    }
    (package_root / "runtime_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n",
        encoding="utf-8",
    )


def build_linux_package(*, output_dir: Path, python_bin: str | None = None) -> Path:
    """Assemble Linux runtime package with bundled venv."""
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

    print("Creating bundled Python venv...")
    _create_linux_venv(runtime / "venv", python_bin=python_bin)

    print("Copying API and runtime source...")
    _copy_tree(ROOT / "api", runtime / "api")
    _copy_tree(ROOT / "COSMOLOGY", runtime / "COSMOLOGY", ignore=COSMOLOGY_IGNORE)
    _copy_tree(ROOT / "CALENDAR", runtime / "CALENDAR", ignore=CALENDAR_IGNORE)
    _copy_tree(ROOT / "CALENDAR_UI_GRID_ADAPTER", runtime / "CALENDAR_UI_GRID_ADAPTER")
    data_root = runtime / "DATA"
    data_root.mkdir(parents=True)
    _copy_file(ROOT / "DATA" / "__init__.py", data_root / "__init__.py")
    _copy_file(ROOT / "DATA" / "paths.py", data_root / "paths.py")
    _copy_tree(
        ROOT / "DATA" / "reference" / "elp82b",
        data_root / "reference" / "elp82b",
        ignore=DATA_IGNORE,
    )

    print("Copying static frontend...")
    _ensure_static_frontend(package_root)

    print("Copying launcher...")
    _copy_file(ROOT / "scripts" / "orae_aevara_launcher.py", package_root / "launcher" / "orae_aevara_launcher.py")
    _copy_file(ROOT / "scripts" / "runtime_layout.py", package_root / "launcher" / "runtime_layout.py")

    print("Mirroring artifacts manifest layout...")
    _mirror_artifacts(package_root)

    _write_unix_entrypoints(package_root)
    _write_manifest(package_root)

    print("Embedding release WASM + signed manifest...")
    embed_installer_assets(package_root)
    asset_errors = verify_embedded_assets(package_root)
    if asset_errors:
        raise RuntimeError("Linux package release asset verification failed:\n  " + "\n  ".join(asset_errors))

    if (ROOT / "LICENSE.txt").is_file():
        _copy_file(ROOT / "LICENSE.txt", package_root / "LICENSE.txt")
    if (ROOT / "docs" / "ORAE_AEVARA_LINUX_INSTALL.md").is_file():
        _copy_file(
            ROOT / "docs" / "ORAE_AEVARA_LINUX_INSTALL.md",
            package_root / "ORAE_AEVARA_LINUX_INSTALL.md",
        )

    print(f"\nOrae Aevara Linux package ready: {package_root}")
    return package_root


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build Orae Aevara Linux runtime package")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "dist" / "OraeAevara_linux",
        help="Package output directory",
    )
    parser.add_argument("--python", dest="python_bin", default=None, help="python3 executable for venv")
    args = parser.parse_args()
    build_linux_package(output_dir=args.output_dir, python_bin=args.python_bin)
