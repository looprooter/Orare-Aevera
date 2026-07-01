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

from packaged_launchers import write_sealed_entrypoints
from release.embedded_frontend_cert import assert_embedded_frontend_certified, resolve_staged_paths
from release.installer_assets import assert_wasm_tree_matches_certified, synchronize_package_wasm_metadata
from release.installer_seal import verify_installer_seal
from tauri_bundle import copy_desktop_tree_into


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
    synchronize_package_wasm_metadata(package_root)
    assert_wasm_tree_matches_certified(package_root)

    staged_dist, staged_exe, staged_ter = resolve_staged_paths(package_root)
    assert_embedded_frontend_certified(
        dist_dir=staged_dist,
        exe_path=staged_exe,
        ter_file=staged_ter,
        package_tree=package_root,
    )

    write_sealed_entrypoints(package_root)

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
