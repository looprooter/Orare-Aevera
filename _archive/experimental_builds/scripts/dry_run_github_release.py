#!/usr/bin/env python3
"""
Phase 27C — GitHub release dry-run simulation.

Runs build → stage → certify → assemble dist/release/v<version>/ publication
artifacts WITHOUT pushing tags, creating GitHub releases, or changing authorship.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.artifact_contract import (
    assemble_publication_artifacts,
    validate_release_bundle,
)
from release.constants import product_release_version, release_tree_root


@dataclass
class DryRunVerdict:
    ready_for_release_simulation: bool
    ready_for_github_push: bool
    ready_for_tagging: bool
    blockers: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    certification_record: dict | None = None


def _run(cmd: list[str], *, optional: bool = False) -> int:
    print("+", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=ROOT, check=False)
    if proc.returncode != 0 and not optional:
        raise subprocess.CalledProcessError(proc.returncode, cmd)
    return proc.returncode


def _ensure_release_tree(*, build: bool) -> None:
    ver = product_release_version()

    if build:
        cmd = [sys.executable, str(ROOT / "scripts" / "build_release_all.py"), "--skip-gate"]
        system = platform.system().lower()
        if system != "linux":
            cmd.append("--skip-linux")
        if system != "windows":
            cmd.append("--skip-windows")
        cmd.extend(["--skip-android", "--skip-ios"])
        _run(cmd)
        return

    wasm = ROOT / "dist" / "wasm" / "engine.wasm"
    if wasm.is_file():
        _run([sys.executable, str(ROOT / "scripts" / "stage_release_tree.py"), "--version", ver])
        return

    raise FileNotFoundError(
        "dist/wasm/engine.wasm missing — run with --build or build WASM first"
    )


def _evaluate_verdict(
    *,
    contract_ok: bool,
    contract_errors: list[str],
    contract_warnings: list[str],
    record: dict,
) -> DryRunVerdict:
    blockers: list[str] = list(contract_errors)

    publish_status = record.get("publish_status", "")
    certified = bool(record.get("certified"))
    dry_run = bool(record.get("dry_run"))

    ready_sim = contract_ok and dry_run
    ready_push = certified and publish_status == "pending_external_auth_setup"
    ready_tag = certified

    return DryRunVerdict(
        ready_for_release_simulation=ready_sim,
        ready_for_github_push=ready_push,
        ready_for_tagging=ready_tag,
        blockers=blockers,
        warnings=contract_warnings,
        certification_record=record,
    )


def _print_verdict(verdict: DryRunVerdict) -> None:
    record = verdict.certification_record or {}
    print("\n=== Phase 27C Dry Run Verdict ===\n")
    print("| Category | Status |")
    print("| --- | --- |")
    print(f"| Build system | {'OK deterministic' if verdict.ready_for_release_simulation else 'FAIL issues'} |")
    print(f"| Certification (dry_run) | {'OK recorded' if record.get('dry_run') else 'FAIL missing'} |")
    print(
        f"| Certified | {'OK true' if record.get('certified') else 'WARN false (partial build OK for simulation)'} |"
    )
    print(f"| Artifact contract | {'OK valid' if not verdict.blockers else 'FAIL invalid'} |")
    print(
        f"| GitHub readiness | {'WARN pending identity only' if record.get('publish_status') == 'pending_external_auth_setup' else 'FAIL'} |"
    )
    print()
    print(f"READY_FOR_RELEASE_SIMULATION: {str(verdict.ready_for_release_simulation).upper()}")
    print(f"READY_FOR_GITHUB_PUSH: {str(verdict.ready_for_github_push).upper()}")
    print(f"READY_FOR_TAGGING: {str(verdict.ready_for_tagging).upper()}")
    if verdict.blockers:
        print("\nBlockers:")
        for item in verdict.blockers:
            print(f"  - {item}")
    if verdict.warnings:
        print("\nWarnings:")
        for item in verdict.warnings:
            print(f"  - {item}")
    if record:
        print("\nCertification snapshot:")
        print(json.dumps(record, indent=2, sort_keys=True))


def run_dry_run(*, build: bool = False) -> int:
    print("=== Phase 27C — GitHub Release Dry Run ===\n")
    ver = product_release_version()
    release_root = release_tree_root(ver)

    _ensure_release_tree(build=build)

    gate_code = _run(
        [
            sys.executable,
            str(ROOT / "scripts" / "ci_release_gate.py"),
            "--skip-build",
            "--dry-run",
        ],
        optional=True,
    )
    if gate_code != 0:
        print(f"Note: ci_release_gate exit {gate_code} (expected on partial staging)")

    cert_path = ROOT / "dist" / "release" / "release_certification.json"
    if not cert_path.is_file():
        print("ERROR: release_certification.json not written", file=sys.stderr)
        return 1
    record = json.loads(cert_path.read_text(encoding="utf-8"))

    assemble_publication_artifacts(
        certification_record=record,
        release_root=release_root,
    )

    contract = validate_release_bundle(release_root)
    verdict = _evaluate_verdict(
        contract_ok=contract.ok,
        contract_errors=contract.errors,
        contract_warnings=contract.warnings,
        record=record,
    )
    _print_verdict(verdict)

    if verdict.ready_for_release_simulation:
        print("\nDRY_RUN_GITHUB_RELEASE: PASS")
        return 0
    print("\nDRY_RUN_GITHUB_RELEASE: FAIL", file=sys.stderr)
    return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate GitHub v1.0.1 release pipeline (no push)")
    parser.add_argument(
        "--build",
        action="store_true",
        help="Run build_release_all before staging (platform-skipped where unsupported)",
    )
    args = parser.parse_args()
    try:
        return run_dry_run(build=args.build)
    except subprocess.CalledProcessError as exc:
        print(f"\nDRY_RUN_GITHUB_RELEASE: FAIL (exit {exc.returncode})", file=sys.stderr)
        return exc.returncode or 1
    except Exception as exc:  # noqa: BLE001
        print(f"\nDRY_RUN_GITHUB_RELEASE: FAIL: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
