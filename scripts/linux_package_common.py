"""
Phase 26D.1 — shared Linux desktop package assembly (sealed Tauri + WASM).
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from release.installer_assets import verify_embedded_assets  # noqa: E402
from tauri_bundle import (  # noqa: E402
    UNIX_BIN_NAME,
    copy_desktop_tree_into,
    verify_desktop_tree,
)


def _write_unix_entrypoints(package_root: Path) -> None:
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


def build_linux_package(*, output_dir: Path, python_bin: str | None = None) -> Path:
    """Assemble sealed Linux desktop package (Tauri binary + WASM frontend)."""
    del python_bin  # legacy — no Python venv in sealed installers

    package_root = output_dir.resolve()
    if package_root.exists():
        shutil.rmtree(package_root)
    package_root.mkdir(parents=True)

    (package_root / "logs").mkdir()
    (package_root / "user").mkdir()

    print("Staging self-contained desktop Tauri + WASM tree...")
    copy_desktop_tree_into(package_root)

    _write_unix_entrypoints(package_root)

    asset_errors = verify_embedded_assets(package_root)
    if asset_errors:
        raise RuntimeError("Linux package release asset verification failed:\n  " + "\n  ".join(asset_errors))

    tree_errors = verify_desktop_tree(package_root)
    if tree_errors:
        raise RuntimeError("Sealed Linux package verification failed:\n  " + "\n  ".join(tree_errors))

    if (ROOT / "LICENSE.txt").is_file():
        shutil.copy2(ROOT / "LICENSE.txt", package_root / "LICENSE.txt")
    if (ROOT / "docs" / "ORAE_AEVARA_LINUX_INSTALL.md").is_file():
        shutil.copy2(
            ROOT / "docs" / "ORAE_AEVARA_LINUX_INSTALL.md",
            package_root / "ORAE_AEVARA_LINUX_INSTALL.md",
        )

    print(f"\nOrae Aevara Linux sealed package ready: {package_root}")
    return package_root


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build Orae Aevara Linux sealed desktop package")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "dist" / "OraeAevara_linux",
        help="Package output directory",
    )
    parser.add_argument("--python", dest="python_bin", default=None, help="ignored (legacy)")
    args = parser.parse_args()
    build_linux_package(output_dir=args.output_dir, python_bin=args.python_bin)
