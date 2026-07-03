#!/usr/bin/env python3
"""
Phase CLEAN-16 — minimal production build orchestrator.

Active chain: WASM → mobile staging → frontend export → Tauri build.
Installer Pipeline V1 is retired. See _archive/installer_pipeline_v1/V1_RETIREMENT.md
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _run(cmd: list[str], *, cwd: Path | None = None) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd or ROOT, check=True)


def build_project(
    *,
    skip_wasm: bool = False,
    skip_mobile: bool = False,
    skip_frontend: bool = False,
    skip_tauri: bool = False,
    **_: object,
) -> None:
    print("=== Orae Aevara Project Build (CLEAN-16) ===\n")
    print("Installer Pipeline V1 is retired. See _archive/installer_pipeline_v1/V1_RETIREMENT.md\n")

    if not skip_wasm:
        _run([sys.executable, str(ROOT / "scripts" / "build" / "build_wasm_engine.py")])

    if not skip_mobile:
        _run([sys.executable, str(ROOT / "scripts" / "build" / "stage_mobile_wasm.py")])

    from buildlib.uaec import (
        assemble_unified_bundle,
        mirror_unified_to_desktop,
        mirror_unified_to_expo,
        mirror_unified_to_frontend_assets,
    )
    from buildlib.dist_layout import ARTIFACT_DESKTOP, ARTIFACT_FRONTEND

    assemble_unified_bundle()
    mirror_unified_to_expo()

    if not skip_frontend:
        _run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build" / "build_static_frontend.py"),
                "--runtime-mode",
                "release",
            ]
        )
        mirror_unified_to_frontend_assets(ARTIFACT_FRONTEND)

    if not skip_tauri:
        _run([sys.executable, str(ROOT / "scripts" / "build" / "build_tauri_release.py")])
        mirror_unified_to_desktop(ARTIFACT_DESKTOP)

    if not os.environ.get("ORAE_SKIP_ARTIFACT_VERIFY"):
        sys.path.insert(0, str(ROOT / "scripts" / "audit"))
        from artifact_integrity_snapshot import run_artifact_snapshot
        from validate_artifacts import run_artifact_validation

        from buildlib.validate_uaec_export import validate_uaec_export

        validate_uaec_export()
        run_artifact_snapshot()
        run_artifact_validation()

    print("\nProject build complete.")
    print("  dist/artifacts/unified/  (UAEC source of truth)")
    print("  dist/artifacts/wasm/engine.wasm")
    print("  AstroApp/assets/")
    print("  dist/artifacts/frontend/")
    print("  dist/artifacts/desktop/")
    print("\nBUILD_PROJECT_OK")


def main() -> int:
    parser = argparse.ArgumentParser(description="Minimal Orae Aevara project build")
    parser.add_argument("--skip-wasm", action="store_true")
    parser.add_argument("--skip-mobile", action="store_true")
    parser.add_argument("--skip-frontend", action="store_true")
    parser.add_argument("--skip-tauri", action="store_true")
    parser.add_argument("--skip-windows", action="store_true")
    parser.add_argument("--skip-linux", action="store_true")
    parser.add_argument("--skip-android", action="store_true")
    parser.add_argument("--skip-ios", action="store_true")
    parser.add_argument("--skip-gate", action="store_true")
    parser.add_argument("--allow-missing-eas", action="store_true")
    args = parser.parse_args()
    try:
        build_project(
            skip_wasm=args.skip_wasm,
            skip_mobile=args.skip_mobile,
            skip_frontend=args.skip_frontend,
            skip_tauri=args.skip_tauri,
        )
    except subprocess.CalledProcessError as exc:
        print(f"\nBUILD_PROJECT_FAILED (exit {exc.returncode})", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:  # noqa: BLE001
        print(f"\nBUILD_PROJECT_FAILED: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
