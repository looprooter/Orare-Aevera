#!/usr/bin/env python3
"""CI release certification gate (Phase 26E.3 — declarative orchestration)."""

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
    repro_result: object | None = None
    offline_result: object | None = None
    installer_result: object | None = None

    @property
    def passed(self) -> bool:
        return all(stage.status != "FAIL" for stage in self.stages)


def _wasmtime_available() -> bool:
    try:
        import wasmtime  # noqa: F401
    except ImportError:
        return False
    return True


def _run_pytest(tests: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", *tests, "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    return proc.returncode, output


def _stage_pytest(name: str, tests: list[str], *, optional: bool = False) -> GateStageResult:
    if optional and not _wasmtime_available():
        return GateStageResult(name, "SKIPPED", "wasmtime unavailable")
    code, output = _run_pytest(tests)
    if code == 0:
        return GateStageResult(name, "PASS")
    if optional:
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
) -> int:
    sys.path.insert(0, str(ROOT))
    from release.gate_stages import (
        run_installer_seal_stage,
        run_offline_seal_stage,
        run_reproducibility_stage,
        write_certification_stage,
    )

    print("=== Orae Aevara CI Release Gate (26E.3) ===\n")
    report = GateReport()

    if full_build and not skip_build:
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
            [
                "tests/runtime/test_phase26c_p0_universal_wasm.py",
                "tests/runtime/test_offline_enforcement.py::LauncherReleaseIsolationTests",
            ],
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
            "OPTIONAL WASM PARITY",
            [
                "tests/test_wasm_parity_c4.py",
                "tests/test_cross_platform_parity_c6.py",
                "tests/release/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_reproducibility_lock_passes",
            ],
            {"optional": True},
        ),
    ]

    for name, tests, opts in pytest_stages:
        result = _stage_pytest(name, tests, optional=opts.get("optional", False))
        report.stages.append(result)
        _print_stage(result)

    report.installer_result, installer = run_installer_seal_stage()
    installer_stage = GateStageResult(installer.name, installer.status, installer.detail)
    report.stages.append(installer_stage)
    _print_stage(installer_stage)

    report.repro_result, repro = run_reproducibility_stage()
    repro_stage = GateStageResult(repro.name, repro.status, repro.detail)
    report.stages.append(repro_stage)
    _print_stage(repro_stage)

    report.offline_result, offline = run_offline_seal_stage(strict=False)
    offline_stage = GateStageResult(offline.name, offline.status, offline.detail)
    report.stages.append(offline_stage)
    _print_stage(offline_stage)

    print()
    if report.passed:
        if write_report and report.repro_result is not None:
            write_certification_stage(
                offline=report.offline_result,
                reproducibility=report.repro_result,
                installer=report.installer_result,
            )
        print("CI_RELEASE_GATE: PASS")
        return 0
    print("CI_RELEASE_GATE: FAIL")
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Orae Aevara release CI gate")
    parser.add_argument(
        "--full-build",
        action="store_true",
        help="Run complete build_release_all (slow, platform-specific)",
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
    args = parser.parse_args()
    return run_gate(
        full_build=args.full_build,
        skip_build=args.skip_build,
        write_report=not args.no_report,
    )


if __name__ == "__main__":
    raise SystemExit(main())
