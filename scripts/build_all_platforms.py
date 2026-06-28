#!/usr/bin/env python3
"""
Unified release build orchestrator (Phase 25.C6).

Single entry point for production release builds.
"""

from __future__ import annotations

import argparse
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.constants import product_release_version, read_engine_version_constants
from release.manifest_builder import build_manifest
from release.reproducibility_lock import (
    ReproducibilityError,
    assert_engine_version_unchanged,
    run_all_checks,
    snapshot_engine_version,
)

PRODUCT_VERSION = product_release_version()


def _run(cmd: list[str], *, cwd: Path | None = None, optional: bool = False) -> bool:
    print("+", " ".join(cmd))
    result = subprocess.run(cmd, cwd=cwd or ROOT, check=False)
    if result.returncode != 0:
        if optional:
            print(f"  ! optional step failed (exit {result.returncode}) — continuing")
            return False
        raise subprocess.CalledProcessError(result.returncode, cmd)
    return True


def build_all(
    *,
    skip_wasm: bool = False,
    skip_mobile: bool = False,
    skip_frontend: bool = False,
    skip_windows: bool = False,
    skip_linux: bool = False,
    skip_tauri: bool = False,
    skip_parity: bool = False,
) -> None:
    constants = read_engine_version_constants()
    if not constants.get("release_frozen"):
        raise ReproducibilityError("RELEASE_FROZEN must be True before build_all_platforms")

    version_before = snapshot_engine_version()

    if not skip_wasm:
        _run([sys.executable, str(ROOT / "scripts" / "build_wasm_engine.py")])

    if not skip_mobile:
        _run([sys.executable, str(ROOT / "scripts" / "stage_mobile_wasm.py")])

    if not skip_frontend:
        _run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build_static_frontend.py"),
                "--runtime-mode",
                "release",
            ]
        )

    system = platform.system().lower()
    if not skip_windows and system == "windows":
        _run(
            [sys.executable, str(ROOT / "scripts" / "build_windows_installer.py")],
            optional=True,
        )

    if not skip_linux and system == "linux":
        _run(
            [sys.executable, str(ROOT / "scripts" / "build_linux_appimage.py")],
            optional=True,
        )
        _run(
            [sys.executable, str(ROOT / "scripts" / "build_linux_flatpak.py")],
            optional=True,
        )

    if not skip_tauri:
        tauri_dir = ROOT / "tauri" / "src-tauri"
        if (tauri_dir / "Cargo.toml").is_file():
            _run(["cargo", "build", "--release"], cwd=tauri_dir, optional=True)

    manifest = build_manifest()
    _run([sys.executable, str(ROOT / "scripts" / "stage_release_tree.py"), "--version", PRODUCT_VERSION])

    version_after = snapshot_engine_version()
    assert_engine_version_unchanged(version_before, version_after)
    run_all_checks(include_wasm_parity=not skip_parity)

    if not skip_parity:
        _run(
            [
                sys.executable,
                "-m",
                "pytest",
                "tests/test_cross_platform_parity_c6.py",
                "tests/test_release_integrity_c6.py",
                "-q",
            ]
        )

    print(f"Release manifest engine_contract={manifest['engine_contract_version']}")
    print("BUILD_ALL_PLATFORMS_OK")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build all Orae Aevara release artifacts")
    parser.add_argument("--skip-wasm", action="store_true")
    parser.add_argument("--skip-mobile", action="store_true")
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--skip-windows", action="store_true")
    parser.add_argument("--skip-linux", action="store_true")
    parser.add_argument("--skip-tauri", action="store_true")
    parser.add_argument("--skip-parity", action="store_true")
    args = parser.parse_args()

    try:
        build_all(
            skip_wasm=args.skip_wasm,
            skip_mobile=args.skip_mobile,
            skip_frontend=args.skip_frontend,
            skip_windows=args.skip_windows,
            skip_linux=args.skip_linux,
            skip_tauri=args.skip_tauri,
            skip_parity=args.skip_parity,
        )
    except (subprocess.CalledProcessError, ReproducibilityError, RuntimeError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
