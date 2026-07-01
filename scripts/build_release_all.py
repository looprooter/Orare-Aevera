#!/usr/bin/env python3
"""
Phase 25.C7 — master release build orchestrator (build-time orchestration only).

Single entry point for full cross-platform installer production.
Stages WASM, frontend, platform packages, and release tree — then invokes CI gate.

This script does NOT define runtime boot or execution order.
Runtime truth: runtimeEntry.ts → wasmMobileRuntime.ts → wasmLoader.ts → wasmEngineCore.ts
Installer boot specification: AstroApp/src/platform/installerBoot.ts (declarative, not executed).
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.constants import product_release_version
from release.installer_config import load_installer_config
from release.manifest_builder import build_manifest
from release.reproducibility_lock import (
    ReproducibilityError,
    assert_engine_version_unchanged,
    run_all_checks,
    snapshot_engine_version,
)

PRODUCT_VERSION = product_release_version()


def _windows_wsl_repo_path() -> str:
    """Map Windows repo root to a WSL mount path (e.g. C:\\foo -> /mnt/c/foo)."""
    drive = ROOT.drive.rstrip(":").lower()
    tail = str(ROOT).split(":", 1)[1].replace("\\", "/")
    return f"/mnt/{drive}{tail}"


def _run(cmd: list[str], *, cwd: Path | None = None, optional: bool = False) -> bool:
    print("+", " ".join(cmd))
    result = subprocess.run(cmd, cwd=cwd or ROOT, check=False)
    if result.returncode != 0:
        if optional:
            print(f"  ! optional step failed (exit {result.returncode}) — continuing")
            return False
        raise subprocess.CalledProcessError(result.returncode, cmd)
    return True


def _wsl_distro() -> str:
    """Return default WSL distro name (wsl -l -q emits UTF-16 on Windows)."""
    proc = subprocess.run(
        ["wsl", "-l", "-q"],
        capture_output=True,
        check=False,
    )
    raw = proc.stdout or b""
    if raw.startswith(b"\xff\xfe") or b"\x00" in raw[:80]:
        text = raw.decode("utf-16-le", errors="ignore")
    else:
        text = raw.decode("utf-8", errors="ignore")
    for line in text.replace("\x00", "").splitlines():
        name = line.strip().lstrip("*").strip()
        if name:
            return name
    return "Ubuntu"


def build_release_all(
    *,
    skip_wasm: bool = False,
    skip_mobile: bool = False,
    skip_frontend: bool = False,
    skip_windows: bool = False,
    skip_linux: bool = False,
    skip_android: bool = False,
    skip_ios: bool = False,
    skip_gate: bool = False,
    allow_missing_eas: bool = False,
) -> None:
    config = load_installer_config()
    if not config.version:
        raise ReproducibilityError("installer version missing")

    print(f"=== Orae Aevara Release Build v{config.version} ===\n")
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

    if not skip_windows or not skip_linux:
        _run([sys.executable, str(ROOT / "scripts" / "build_tauri_release.py")])

    system = platform.system().lower()

    if not skip_windows and system == "windows":
        _run(
            [sys.executable, str(ROOT / "scripts" / "build_windows_installer.py")],
        )
    elif not skip_windows:
        print("  ! skipping Windows installer (requires Windows host)")

    if not skip_linux and system == "linux":
        _run(
            [sys.executable, str(ROOT / "scripts" / "build_linux_release.py")],
            optional=True,
        )
    elif not skip_linux and system == "windows" and shutil.which("wsl"):
        wsl_root = _windows_wsl_repo_path()
        distro = _wsl_distro()
        linux_cmd = f"cd '{wsl_root}' && python3 scripts/build_linux_release.py"
        print(f"  attempting Linux release via WSL ({distro})...")
        _run(["wsl", "-d", distro, "-e", "bash", "-lc", linux_cmd], optional=True)
    elif not skip_linux:
        print("  ! skipping Linux release (requires Linux host or WSL)")

    if not skip_android:
        android_cmd = [sys.executable, str(ROOT / "scripts" / "build_android_release.py")]
        if allow_missing_eas:
            android_cmd.append("--allow-missing-eas")
        _run(android_cmd, optional=allow_missing_eas)

    if not skip_ios:
        ios_cmd = [sys.executable, str(ROOT / "scripts" / "build_ios_release.py")]
        if allow_missing_eas:
            ios_cmd.append("--allow-missing-eas")
        _run(ios_cmd, optional=allow_missing_eas)

    manifest = build_manifest()
    _run([sys.executable, str(ROOT / "scripts" / "stage_release_tree.py"), "--version", PRODUCT_VERSION])

    from release.artifact_signer import sign_manifest

    signature = sign_manifest(manifest)
    print(f"Release signature: {signature}")

    run_all_checks(include_wasm_parity=True)

    version_after = snapshot_engine_version()
    assert_engine_version_unchanged(version_before, version_after)

    if not skip_gate:
        gate_cmd = [sys.executable, str(ROOT / "scripts" / "ci_release_gate.py"), "--skip-build"]
        _run(gate_cmd)

    print("\nBUILD_RELEASE_ALL_OK")


def main() -> int:
    parser = argparse.ArgumentParser(description="Master Orae Aevara release build")
    parser.add_argument("--skip-wasm", action="store_true")
    parser.add_argument("--skip-mobile", action="store_true")
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--skip-windows", action="store_true")
    parser.add_argument("--skip-linux", action="store_true")
    parser.add_argument("--skip-android", action="store_true")
    parser.add_argument("--skip-ios", action="store_true")
    parser.add_argument("--skip-gate", action="store_true")
    parser.add_argument(
        "--allow-missing-eas",
        action="store_true",
        help="Allow Android/iOS steps without EAS cloud/local build output",
    )
    args = parser.parse_args()
    try:
        build_release_all(
            skip_wasm=args.skip_wasm,
            skip_mobile=args.skip_mobile,
            skip_frontend=args.skip_frontend,
            skip_windows=args.skip_windows,
            skip_linux=args.skip_linux,
            skip_android=args.skip_android,
            skip_ios=args.skip_ios,
            skip_gate=args.skip_gate,
            allow_missing_eas=args.allow_missing_eas,
        )
    except subprocess.CalledProcessError as exc:
        print(f"\nBUILD_RELEASE_ALL_FAILED (exit {exc.returncode})", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:  # noqa: BLE001
        print(f"\nBUILD_RELEASE_ALL_FAILED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
