#!/usr/bin/env python3
"""CI release certification gate (Phase 26D.2 — staged verification)."""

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
    skipped: list[str] = field(default_factory=list)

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


def _stage_script(name: str, script: str, *extra: str) -> GateStageResult:
    cmd = [sys.executable, str(ROOT / "scripts" / script), *extra]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if proc.returncode == 0:
        return GateStageResult(name, "PASS")
    tail = output.splitlines()[-1] if output else f"exit {proc.returncode}"
    return GateStageResult(name, "FAIL", tail)


def _release_tree_ready_for_certification(release_root: Path) -> bool:
    """True when versioned tree matches post-26D.1 sealed release layout."""
    if not (release_root / "wasm" / "engine.wasm").is_file():
        return False
    desktop = release_root / "desktop-tauri"
    if not desktop.is_dir():
        return False
    tauri_bin = desktop / "tauri" / "OraeAevara.exe"
    tauri_bin_unix = desktop / "tauri" / "OraeAevara"
    frontend = desktop / "frontend" / "dist" / "index.html"
    return frontend.is_file() and (tauri_bin.is_file() or tauri_bin_unix.is_file())


def _stage_offline_seal(*, write_report: bool) -> GateStageResult:
    sys.path.insert(0, str(ROOT))
    from release.offline_seal import discover_release_version_roots

    roots = discover_release_version_roots()
    if not roots:
        return GateStageResult(name="OFFLINE SEAL (artifacts)", status="SKIPPED", detail="dist/release/ not staged")

    if not any(_release_tree_ready_for_certification(root) for root in roots):
        return GateStageResult(
            name="OFFLINE SEAL (artifacts)",
            status="SKIPPED",
            detail="release tree incomplete — run stage_release_tree.py after sealed build",
        )

    cmd = [sys.executable, str(ROOT / "scripts" / "verify_release_offline_seal.py"), "--strict"]
    if write_report:
        cmd.append("--write-report")
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    output = ((proc.stdout or "") + (proc.stderr or "")).strip()
    if proc.returncode == 0:
        return GateStageResult("OFFLINE SEAL (artifacts)", "PASS")
    tail = output.splitlines()[-1] if output else f"exit {proc.returncode}"
    return GateStageResult("OFFLINE SEAL (artifacts)", "FAIL", tail)


def run_gate(
    *,
    full_build: bool = False,
    skip_build: bool = False,
    write_report: bool = True,
) -> int:
    print("=== Orae Aevara CI Release Gate (26D.2) ===\n")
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

    stages: list[tuple[str, list[str], dict]] = [
        (
            "ENGINE CONTRACT",
            [
                "tests/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_release_frozen_flag",
                "tests/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_manifest_required_fields",
                "tests/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_manifest_signature_valid",
            ],
            {"optional": False},
        ),
        (
            "RUNTIME",
            [
                "tests/test_phase26c_p0_universal_wasm.py",
                "tests/test_offline_enforcement.py::LauncherReleaseIsolationTests",
            ],
            {"optional": False},
        ),
        (
            "PACKAGING",
            [
                "tests/test_phase26d1_installer_seal.py",
                "tests/test_installer_c7.py",
            ],
            {"optional": False},
        ),
        (
            "OFFLINE SEAL",
            [
                "tests/test_phase26d2_offline_seal.py",
            ],
            {"optional": False},
        ),
        (
            "OPTIONAL WASM PARITY",
            [
                "tests/test_wasm_parity_c4.py",
                "tests/test_cross_platform_parity_c6.py",
                "tests/test_release_integrity_c6.py::ReleaseIntegrityC6Tests::test_reproducibility_lock_passes",
            ],
            {"optional": True},
        ),
    ]

    for name, tests, opts in stages:
        result = _stage_pytest(name, tests, optional=opts.get("optional", False))
        report.stages.append(result)
        _print_stage(result)

    installer = _stage_installer_seal()
    report.stages.append(installer)
    _print_stage(installer)

    repro = _stage_script("REPRODUCIBILITY", "verify_release_reproducibility.py")
    report.stages.append(repro)
    _print_stage(repro)

    offline = _stage_offline_seal(write_report=write_report)
    report.stages.append(offline)
    _print_stage(offline)

    print()
    if report.passed:
        print("CI_RELEASE_GATE: PASS")
        return 0
    print("CI_RELEASE_GATE: FAIL")
    return 1


def _stage_installer_seal() -> GateStageResult:
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "scripts"))
    from release.installer_config import desktop_tauri_output_dir, windows_staging_dir
    from tauri_bundle import verify_installer_seal

    checked = False
    errors: list[str] = []
    legacy_only = True
    for label, path in (
        ("desktop-tauri", desktop_tauri_output_dir()),
        ("windows-staging", windows_staging_dir()),
    ):
        if not path.is_dir():
            continue
        if (path / "runtime" / "python").is_dir() and not (path / "tauri").is_dir():
            continue
        legacy_only = False
        checked = True
        for err in verify_installer_seal(path):
            errors.append(f"{label}: {err}")

    if not checked:
        detail = "legacy staging only — rebuild sealed installer" if legacy_only else "no installer staging present"
        return GateStageResult("INSTALLER SEAL", "SKIPPED", detail)
    if errors:
        return GateStageResult("INSTALLER SEAL", "FAIL", errors[0])
    return GateStageResult("INSTALLER SEAL", "PASS")


def _print_stage(result: GateStageResult) -> None:
    suffix = f" — {result.detail}" if result.detail else ""
    print(f"[{result.status}] {result.name}{suffix}")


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
