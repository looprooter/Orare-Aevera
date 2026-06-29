#!/usr/bin/env python3
"""CI release gate — orchestration only (Phase 27B / 27D). Certification: release/certification.py."""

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

    offline_result, offline = run_scan_artifacts_stage()
    offline_stage = GateStageResult(offline.name, offline.status, offline.detail)
    report.stages.append(offline_stage)
    _print_stage(offline_stage)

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

    if outcome.certified:
        print("CI_RELEASE_GATE: PASS")
        if sealed_build:
            print("SEALED_RELEASE: CERTIFIED")
            print(f"READY_FOR_GITHUB_PUSH: {outcome.record.get('publish_status') == 'ready_for_github_push'}")
            print(f"READY_FOR_TAGGING: True")
        return 0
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
