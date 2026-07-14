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

    from buildlib.pyodide_bundle import build_cosmology_bundle

    build_cosmology_bundle()

    from buildlib.uaec import (
        assemble_unified_bundle,
        mirror_unified_to_desktop,
        mirror_unified_to_expo,
    )
    from buildlib.dist_layout import ARTIFACT_DESKTOP, ARTIFACT_FRONTEND

    assemble_unified_bundle()
    mirror_unified_to_expo()

    from buildlib.runtime_bundle import (
        ShellTarget,
        assemble_runtime_bundle,
        stage_all_shell_bundles,
        stage_shell_runtime_bundle,
    )

    # OBS-3G2-B: exactly one canonical assemble; shells are copies only.
    assemble_runtime_bundle(rebuild=True)
    stage_all_shell_bundles()

    if not skip_frontend:
        _run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build" / "build_static_frontend.py"),
                "--runtime-mode",
                "release",
            ]
        )
        # UAEC mirror + WEB runtime_bundle stage + FPR already completed inside
        # build_static_frontend. Do not mutate ARTIFACT_FRONTEND after FPR.

    if not skip_tauri:
        _run([sys.executable, str(ROOT / "scripts" / "build" / "build_tauri_release.py")])
        mirror_unified_to_desktop(ARTIFACT_DESKTOP)
        # Tauri staging rmtree's desktop/ — restore Runtime Bundle mirror only.
        stage_shell_runtime_bundle(ShellTarget.DESKTOP)

        from buildlib.release_lock import assemble_release_lock, assert_release_lock
        from buildlib.release_provenance import fpr_path, ter_path

        sys.path.insert(0, str(ROOT / "scripts" / "build"))
        from tauri_bundle import find_tauri_cargo_binary, tauri_cargo_release_dir

        exe = find_tauri_cargo_binary()
        if exe is None:
            raise RuntimeError("Tauri binary missing after build — cannot assemble release.lock.json")

        if not fpr_path(ARTIFACT_FRONTEND).is_file():
            raise RuntimeError(
                "FPR missing — dist/artifacts/frontend/.orae-frontend-provenance.json required"
            )
        if not ter_path(tauri_cargo_release_dir()).is_file():
            raise RuntimeError(
                "TER missing — tauri/src-tauri/target/release/.orae-tauri-embed-stamp.json required"
            )

        lock_path = assemble_release_lock(
            exe_path=exe,
            dist_dir=ARTIFACT_FRONTEND,
            cargo_release_dir=tauri_cargo_release_dir(),
            desktop_dir=ARTIFACT_DESKTOP,
            build_command="poetry run python scripts/build/build_project.py",
        )
        assert_release_lock(lock_path, exe_path=exe, dist_dir=ARTIFACT_FRONTEND)
        print(f"  release.lock -> {lock_path.relative_to(ROOT)}")

        # Platform Artifact Layer (Phase B/E/D) — host-gated adapters only.
        from buildlib.platform_matrix import inspect_host_capabilities
        from buildlib.platform_native import (
            host_require_flags,
            produce_native_platform_artifacts,
        )

        flags = host_require_flags()
        platform_result = produce_native_platform_artifacts(
            compile_host_desktop=False,  # Tauri already staged above
            include_mobile=True,
            stage_only=True,
        )
        matrix = inspect_host_capabilities()
        print(
            f"  platform artifacts -> {platform_result.emission.index_path.relative_to(ROOT)} "
            f"({', '.join(platform_result.roles) or 'none'}) "
            f"[host requires: {flags.as_kwargs()}]"
        )
        print(
            "  host capability: "
            f"available=[{', '.join(matrix.available_roles()) or 'none'}] "
            f"unavailable=[{', '.join(matrix.unavailable_roles()) or 'none'}]"
        )
        for note in platform_result.notes:
            print(f"  platform note: {note}")

    certify_enabled = os.environ.get("ORAE_SKIP_CERTIFY", "").strip() not in {
        "1",
        "true",
        "TRUE",
        "yes",
        "YES",
    }
    if not certify_enabled:
        print("Runtime certification skipped (ORAE_SKIP_CERTIFY=1)")
    else:
        from buildlib.runtime_bundle import assert_shell_bundle_parity

        print("\n=== Runtime Certification (OBS-3G2-C) ===")
        try:
            assert_shell_bundle_parity()
            print("  shell Runtime Bundle parity: OK")
        except Exception:
            print("  restaging shell Runtime Bundles for certification freshness...")
            stage_all_shell_bundles()
            assert_shell_bundle_parity()
            print("  shell Runtime Bundle parity: OK (after restage)")

        _run([sys.executable, str(ROOT / "AstroApp" / "scripts" / "certify_runtime.py")])
        print("  Runtime Certification PASS")

        # OBS-3G2 Phase 3B — browser cold-boot after identity certification.
        _run([sys.executable, str(ROOT / "scripts" / "certify_pyodide_browser_boot.py")])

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
    print("  dist/artifacts/pyodide/cosmology_bundle.zip")
    print("  AstroApp/assets/")
    print("  dist/artifacts/frontend/")
    print("  dist/artifacts/desktop/")
    if not skip_tauri:
        print("  dist/artifacts/desktop/release.lock.json")
    if certify_enabled:
        print("  dist/runtime_certification/runtime_certification.json")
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
