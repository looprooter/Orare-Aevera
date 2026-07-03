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

from packaged_launchers import write_sealed_entrypoints
from release.installer_seal import verify_installer_seal
from tauri_bundle import copy_desktop_tree_into


def build_linux_package(*, output_dir: Path, python_bin: str | None = None, desktop_stage: Path | None = None) -> Path:
    """Assemble sealed Linux desktop package (Tauri binary + WASM frontend)."""
    del python_bin  # legacy — no Python venv in sealed installers

    package_root = output_dir.resolve()
    if package_root.exists():
        shutil.rmtree(package_root)
    package_root.mkdir(parents=True)

    (package_root / "logs").mkdir()
    (package_root / "user").mkdir()

    print("Staging self-contained desktop Tauri + WASM tree...")
    copy_desktop_tree_into(package_root, stage=desktop_stage)

    write_sealed_entrypoints(package_root)

    seal_errors = verify_installer_seal(package_root)
    if seal_errors:
        raise RuntimeError("Sealed Linux package verification failed:\n  " + "\n  ".join(seal_errors))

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
