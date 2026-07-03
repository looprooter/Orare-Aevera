#!/usr/bin/env python3
"""
CI release gate — build-time certification orchestration only (Phase 27B / 27D).

Validates contract freeze, installer packaging, distribution seals, and parity at build time.
Does NOT define or execute runtime boot — runtime hash/certificate checks are CI-only.

Active runtime path (authoritative): runtimeEntry → wasmMobileRuntime → wasmLoader → wasmEngineCore.
Installer boot specification (declarative): installerBoot.ts — alignment reference for CI/docs.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass
class GateStageResult:
    name: str
    status: str  # PASS | FAIL | SKIPPED
    detail: str = ""


@dataclass
class GateReport:
    stages: list[GateStageResult] = field(default_factory=list)


def _wasmtime_available() -> bool:
    sys.path.insert(0, str(ROOT))
    from release.wasmtime_guard import wasmtime_available

    return wasmtime_available()


def _run_pytest(tests: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *tests, "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output


def _stage_pytest(
    name: str,
    tests: list[str],
    *,
    optional: bool = False,
    sealed: bool = False,
) -> GateStageResult:
    if optional and not sealed and not _wasmtime_available():
        return GateStageResult(name, "SKIPPED", "wasmtime unavailable")
    if sealed and not _wasmtime_available():
        return GateStageResult(name, "FAIL", "wasmtime required for sealed build")
    code, output = _run_pytest(tests)
    if code == 0:
        return GateStageResult(name, "PASS")
    if optional and not sealed:
        tail = output.strip().splitlines()[-1] if output.strip() else f"exit {code}"
        return GateStageResult(name, "SKIPPED", tail)
    tail = output.strip().splitlines()[-1] if output.strip() else f"exit {code}"
    return GateStageResult(name, "FAIL", tail)


def _print_stage(result: GateStageResult) -> None:
    suffix = f" — {result.detail}" if result.detail else ""
    print(f"[{result.status}] {result.name}{suffix}")


def _stage_release_certification(*, skip_build: bool) -> GateStageResult:
    """Phase 5 — release certificate + distribution lock (orchestration only)."""
    name = "RELEASE CERTIFICATION"
    if skip_build:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "generate_release_certification.py"),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip().splitlines()
            return GateStageResult(name, "FAIL", tail[-1] if tail else "generate failed")
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "verify_release_certification.py"),
                "--skip-gate-subprocess",
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            tail = (proc.stderr or proc.stdout or "").strip().splitlines()
            return GateStageResult(name, "FAIL", tail[-1] if tail else "verify failed")
        return GateStageResult(name, "PASS")

    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_release_certification.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return GateStageResult(name, "FAIL", tail[-1] if tail else f"exit {proc.returncode}")


def _stage_distribution() -> GateStageResult:
    """Phase 6 — cross-platform distribution build, sign, verify."""
    name = "DISTRIBUTION SEAL"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_distribution_gate.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return GateStageResult(name, "FAIL", tail[-1] if tail else f"exit {proc.returncode}")


def _stage_update_channel() -> GateStageResult:
    """Phase 7 — update channel & version registry governance."""
    name = "UPDATE CHANNEL"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_update_channel_gate.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return GateStageResult(name, "FAIL", tail[-1] if tail else f"exit {proc.returncode}")


def _stage_device_simulation() -> GateStageResult:
    """Phase 8 — cross-platform device simulation harness."""
    name = "DEVICE SIMULATION"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_device_simulation_gate.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return GateStageResult(name, "FAIL", tail[-1] if tail else f"exit {proc.returncode}")


def _stage_real_device_validation() -> GateStageResult:
    """Phase 9 — real device validation harness (simulated reports in CI)."""
    name = "REAL DEVICE VALIDATION"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_real_device_gate.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    return GateStageResult(name, "FAIL", tail[-1] if tail else f"exit {proc.returncode}")


def _stage_embedded_frontend_certification(*, sealed: bool) -> GateStageResult:
    """Phase 9.5 — FPR + TER embedded frontend certification before installer packaging."""
    name = "EMBEDDED FRONTEND CERTIFICATION"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "verify_embedded_frontend.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = (proc.stderr or proc.stdout or "").strip().splitlines()
    detail = tail[-1] if tail else f"exit {proc.returncode}"
    if sealed or (ROOT / "frontend" / "dist").is_dir():
        return GateStageResult(name, "FAIL", detail)
    return GateStageResult(name, "SKIPPED", detail)


def _stage_frontend_provenance(*, sealed: bool) -> GateStageResult:
    from release.frontend_provenance import (
        assert_embed_parity,
        assert_tree_embed_parity,
        ProvenanceError,
    )
    from release.installer_config import desktop_tauri_output_dir, windows_staging_dir
    from release.installer_seal import verify_installer_seal

    sys.path.insert(0, str(ROOT / "scripts"))
    from tauri_bundle import find_tauri_cargo_binary, tauri_cargo_release_dir

    name = "FRONTEND PROVENANCE"
    errors: list[str] = []

    dist_dir = ROOT / "frontend" / "dist"
    cargo_exe = find_tauri_cargo_binary()
    if dist_dir.is_dir() and cargo_exe is not None:
        try:
            assert_embed_parity(
                dist_dir=dist_dir,
                exe_path=cargo_exe,
                ter_file=tauri_cargo_release_dir() / ".orae-tauri-embed-stamp.json",
            )
        except ProvenanceError as exc:
            errors.append(str(exc))
    elif sealed:
        errors.append("frontend/dist or cargo Tauri binary missing for provenance gate")

    for label, tree in (
        ("desktop-tauri", desktop_tauri_output_dir()),
        ("windows-staging", windows_staging_dir()),
    ):
        if not tree.is_dir() or not (tree / "tauri").is_dir():
            if sealed:
                errors.append(f"{label}: missing tauri staging tree")
            continue
        try:
            assert_tree_embed_parity(tree)
        except ProvenanceError as exc:
            errors.append(f"{label}: {exc}")
        seal_errors = verify_installer_seal(tree)
        if seal_errors:
            errors.extend(f"{label}: {err}" for err in seal_errors)

    if errors:
        detail = errors[0][:200]
        return GateStageResult(name, "FAIL", detail)
    if not dist_dir.is_dir() and not sealed:
        return GateStageResult(name, "SKIPPED", "no frontend/dist")
    return GateStageResult(name, "PASS")


def run_gate(
    *,
    full_build: bool = False,
    skip_build: bool = False,
    write_report: bool = True,
    dry_run: bool = False,
    sealed_build: bool = False,
) -> int:
    sys.path.insert(0, str(ROOT))
    from release.certification import VerificationFacts, certify
    from release.gate_stages import (
        SEALED_BUILD_STAGES,
        run_reproducibility_stage,
        run_scan_artifacts_stage,
        run_seal_installers_stage,
    )
    from release.offline_seal import SealCheckResult
    from release.wasmtime_guard import require_wasmtime

    gate_label = "27D SEALED" if sealed_build else "27B"
    print(f"=== Orae Aevara CI Release Gate ({gate_label}) ===\n")
    if sealed_build:
        print("Sealed stages:", " -> ".join(SEALED_BUILD_STAGES), "\n")

    if sealed_build and dry_run:
        print("CI_RELEASE_GATE: FAIL — sealed-build incompatible with --dry-run", file=sys.stderr)
        return 1

    if sealed_build:
        try:
            require_wasmtime(context="ci_release_gate --sealed-build")
        except RuntimeError as exc:
            print(f"CI_RELEASE_GATE: FAIL — {exc}", file=sys.stderr)
            return 1

    report = GateReport()

    if sealed_build and not skip_build:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build_release_all.py"),
                "--skip-gate",
                "--allow-missing-eas",
            ],
            cwd=ROOT,
            check=False,
        )
        if proc.returncode != 0:
            print("\nCI_RELEASE_GATE: FAIL (build_release_all sealed build)")
            return proc.returncode
    elif full_build and not skip_build:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_release_all.py")],
            cwd=ROOT,
            check=False,
        )
        if proc.returncode != 0:
            print("\nCI_RELEASE_GATE: FAIL (build_release_all)")
            return proc.returncode
    elif not skip_build:
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "scripts" / "build_release_all.py"),
                "--skip-windows",
                "--skip-linux",
                "--skip-android",
                "--skip-ios",
                "--skip-gate",
            ],
            cwd=ROOT,
            check=False,
        )
        if proc.returncode != 0:
            print("\nCI_RELEASE_GATE: FAIL (core build)")
            return proc.returncode

    pytest_stages: list[tuple[str, list[str], dict]] = [
        (
            "CONTRACT FREEZE",
            ["tests/contract/test_contract_freeze.py"],
            {"optional": False},
        ),
        (
            "ENGINE CONTRACT",
            [
                "tests/release/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_release_frozen_flag",
                "tests/release/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_manifest_required_fields",
                "tests/release/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_manifest_signature_valid",
            ],
            {"optional": False},
        ),
        (
            "RUNTIME",
            ["tests/runtime/offline_core.py"],
            {"optional": False},
        ),
        (
            "PACKAGING",
            [
                "tests/release/test_phase26d1_installer_seal.py",
                "tests/release/test_frontend_provenance.py",
                "tests/release/test_embedded_frontend_cert.py",
                "tests/release/test_installer_c7.py",
            ],
            {"optional": False},
        ),
        (
            "OFFLINE SEAL",
            ["tests/release/test_phase26d2_offline_seal.py"],
            {"optional": False},
        ),
        (
            "WASM PARITY",
            [
                "tests/test_wasm_parity_c4.py",
                "tests/test_cross_platform_parity_c6.py",
                "tests/release/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_reproducibility_lock_passes",
            ],
            {"optional": not sealed_build},
        ),
    ]

    pytest_failed = False
    for name, tests, opts in pytest_stages:
        result = _stage_pytest(
            name,
            tests,
            optional=opts.get("optional", False),
            sealed=sealed_build,
        )
        report.stages.append(result)
        _print_stage(result)
        if result.status == "FAIL":
            pytest_failed = True

    installer_result, installer = run_seal_installers_stage(sealed=sealed_build)
    installer_stage = GateStageResult(installer.name, installer.status, installer.detail)
    report.stages.append(installer_stage)
    _print_stage(installer_stage)

    repro_result, repro = run_reproducibility_stage(
        include_wasm_parity=sealed_build,
        require_wasmtime=sealed_build,
    )
    repro_stage = GateStageResult(repro.name, repro.status, repro.detail)
    report.stages.append(repro_stage)
    _print_stage(repro_stage)

    embedded_frontend_stage = _stage_embedded_frontend_certification(sealed=sealed_build)
    report.stages.append(embedded_frontend_stage)
    _print_stage(embedded_frontend_stage)
    embedded_frontend_failed = embedded_frontend_stage.status == "FAIL"

    provenance_stage = _stage_frontend_provenance(sealed=sealed_build)
    report.stages.append(provenance_stage)
    _print_stage(provenance_stage)
    provenance_failed = provenance_stage.status == "FAIL"

    offline_result, offline = run_scan_artifacts_stage()
    offline_stage = GateStageResult(offline.name, offline.status, offline.detail)
    report.stages.append(offline_stage)
    _print_stage(offline_stage)

    release_cert_stage = _stage_release_certification(skip_build=skip_build)
    report.stages.append(release_cert_stage)
    _print_stage(release_cert_stage)
    release_cert_failed = release_cert_stage.status == "FAIL"

    distribution_stage = _stage_distribution()
    report.stages.append(distribution_stage)
    _print_stage(distribution_stage)
    distribution_failed = distribution_stage.status == "FAIL"

    update_channel_stage = _stage_update_channel()
    report.stages.append(update_channel_stage)
    _print_stage(update_channel_stage)
    update_channel_failed = update_channel_stage.status == "FAIL"

    device_sim_stage = _stage_device_simulation()
    report.stages.append(device_sim_stage)
    _print_stage(device_sim_stage)
    device_sim_failed = device_sim_stage.status == "FAIL"

    real_device_stage = _stage_real_device_validation()
    report.stages.append(real_device_stage)
    _print_stage(real_device_stage)
    real_device_failed = real_device_stage.status == "FAIL"

    facts = VerificationFacts(
        offline=offline_result
        or SealCheckResult(ok=False, errors=["offline seal not evaluated"]),
        installer=installer_result,
        reproducibility=repro_result,
    )

    print()
    outcome = certify(
        facts=facts,
        pytest_passed=not pytest_failed,
        write=write_report,
        dry_run=dry_run,
        sealed_build=sealed_build,
        include_wasm_parity=sealed_build,
    )

    if sealed_build and outcome.certified:
        from release.artifact_contract import assemble_publication_artifacts, validate_release_bundle

        assemble_publication_artifacts(
            certification_record=outcome.record,
            sealed=True,
        )
        contract = validate_release_bundle(sealed=True)
        if not contract.ok:
            print("CI_RELEASE_GATE: FAIL — sealed artifact contract invalid", file=sys.stderr)
            for err in contract.errors[:10]:
                print(f"  x {err}", file=sys.stderr)
            return 1

    if outcome.certified and not provenance_failed and not embedded_frontend_failed and not release_cert_failed and not distribution_failed and not update_channel_failed and not device_sim_failed and not real_device_failed:
        print("CI_RELEASE_GATE: PASS")
        if sealed_build:
            print("SEALED_RELEASE: CERTIFIED")
            print(f"READY_FOR_GITHUB_PUSH: {outcome.record.get('publish_status') == 'ready_for_github_push'}")
            print(f"READY_FOR_TAGGING: True")
        return 0
    if embedded_frontend_failed:
        print("CI_RELEASE_GATE: FAIL — embedded frontend certification", file=sys.stderr)
    if provenance_failed:
        print("CI_RELEASE_GATE: FAIL — frontend/embed provenance", file=sys.stderr)
    print("CI_RELEASE_GATE: FAIL")
    if outcome.errors:
        print("Certification errors:", file=sys.stderr)
        for err in outcome.errors[:10]:
            print(f"  x {err}", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Orae Aevara release CI gate")
    parser.add_argument(
        "--full-build",
        action="store_true",
        help="Run complete build_release_all (slow, platform-specific)",
    )
    parser.add_argument(
        "--sealed-build",
        action="store_true",
        help="27D sealed release: full build, mandatory wasmtime + installer seal",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Only run validation tests against existing artifacts",
    )
    parser.add_argument(
        "--no-report",
        action="store_true",
        help="Do not write release certification report",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="GitHub release simulation: dry_run certification metadata only",
    )
    args = parser.parse_args()
    if args.sealed_build and args.dry_run:
        print("error: --sealed-build and --dry-run are mutually exclusive", file=sys.stderr)
        return 1
    return run_gate(
        full_build=args.full_build or args.sealed_build,
        skip_build=args.skip_build,
        write_report=not args.no_report,
        dry_run=args.dry_run,
        sealed_build=args.sealed_build,
    )


if __name__ == "__main__":
    raise SystemExit(main())
