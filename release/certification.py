"""
Phase 27B — single certification authority.

ONLY this module may:
- set certified = true / false
- write release_certification.json and RELEASE_REPORT.md

All other release/ modules are fact producers only.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from release.constants import ROOT, product_release_version, read_engine_version_constants
from release.hash_utils import sha256_bytes
from release.installer_seal import InstallerSealResult, verify as verify_installer_seal
from release.offline_seal import SealCheckResult, verify_all_release_trees
from release.reproducibility_verify import ReproducibilityResult, verify_release_reproducibility


def release_certification_dir() -> Path:
    return ROOT / "dist" / "release"


@dataclass
class VerificationFacts:
    """Structured contributor outputs — no certification decision."""

    offline: SealCheckResult
    installer: InstallerSealResult
    reproducibility: ReproducibilityResult


@dataclass
class CertificationOutcome:
    certified: bool
    record: dict[str, Any]
    errors: list[str] = field(default_factory=list)


def _git_commit() -> str:
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode == 0:
            return proc.stdout.strip()
    except OSError:
        pass
    return "unknown"


def collect_verification_facts(
    *,
    offline: SealCheckResult | None = None,
    installer: InstallerSealResult | None = None,
    reproducibility: ReproducibilityResult | None = None,
    include_wasm_parity: bool = False,
) -> VerificationFacts:
    """
    Run verification contributors in DAG order (facts only).

    offline_seal → installer_seal → reproducibility
    (manifest + artifact scan are merged into offline_seal)
    """
    return VerificationFacts(
        offline=offline or verify_all_release_trees(),
        installer=installer or verify_installer_seal(),
        reproducibility=reproducibility
        or verify_release_reproducibility(include_wasm_parity=include_wasm_parity),
    )


def _certification_hash(record: dict[str, Any]) -> str:
    payload = {k: v for k, v in record.items() if k != "certification_hash"}
    canonical = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    return f"sha256:{sha256_bytes(canonical.encode('utf-8'))}"


def decide_certification(
    facts: VerificationFacts,
    *,
    pytest_passed: bool = True,
    dry_run: bool = False,
    sealed_build: bool = False,
) -> dict[str, Any]:
    """Compute certification record. Sole authority for certified=true/false."""
    if sealed_build and dry_run:
        raise ValueError("sealed_build and dry_run are mutually exclusive (27D)")

    constants = read_engine_version_constants()

    offline_seal = facts.offline.ok
    installer_seal = facts.installer.checked and facts.installer.ok
    if sealed_build:
        installer_seal = installer_seal and facts.installer.sealed
    manifest_verified = facts.offline.manifest_verified and facts.offline.signature_verified
    artifact_scan_clean = facts.offline.ok and not facts.offline.forbidden_hits
    reproducibility_verified = facts.reproducibility.ok

    errors: list[str] = []
    errors.extend(facts.offline.errors)
    errors.extend(facts.installer.errors)
    errors.extend(facts.reproducibility.errors)
    if not facts.installer.checked:
        errors.append("installer seal not evaluated — staging missing or incomplete")
    if sealed_build and not facts.installer.sealed:
        errors.append("installer_seal.json sealed=false or missing")
    if sealed_build and constants["wasm_engine_version"] != "1.0.0":
        errors.append(f"wasm_engine must be 1.0.0 for sealed release (got {constants['wasm_engine_version']})")
    if sealed_build and constants["engine_contract_version"] != "v1":
        errors.append(
            f"engine_contract must be v1 for sealed release (got {constants['engine_contract_version']})"
        )
    if not pytest_passed:
        errors.append("pytest certification stages failed")

    warnings: list[str] = []
    warnings.extend(facts.offline.warnings)
    warnings.extend(facts.installer.warnings)
    warnings.extend(facts.reproducibility.warnings)

    certified = (
        pytest_passed
        and offline_seal
        and installer_seal
        and manifest_verified
        and artifact_scan_clean
        and reproducibility_verified
        and not errors
    )

    record: dict[str, Any] = {
        "version": constants["product_release_version"] or product_release_version(),
        "engine_contract": constants["engine_contract_version"],
        "wasm_engine": constants["wasm_engine_version"],
        "calendar_artifact": constants["calendar_artifact_id"],
        "offline_seal": offline_seal,
        "installer_seal": installer_seal,
        "manifest_verified": manifest_verified,
        "artifact_scan_clean": artifact_scan_clean,
        "reproducibility_verified": reproducibility_verified,
        "certified": certified,
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": _git_commit(),
        "pytest_passed": pytest_passed,
        "errors": errors,
        "warnings": warnings,
    }
    if dry_run:
        record["dry_run"] = True
        record["publish_status"] = "pending_external_auth_setup"
    elif sealed_build and certified:
        record["sealed_build"] = True
        record["publish_status"] = "ready_for_github_push"
    elif sealed_build:
        record["sealed_build"] = True
        record["publish_status"] = "blocked"
    record["certification_hash"] = _certification_hash(record)
    return record


def render_release_report_md(record: dict[str, Any]) -> str:
    status = "CERTIFIED" if record.get("certified") else "NOT CERTIFIED"
    lines = [
        f"# Orae Aevara Release Report — v{record['version']}",
        "",
        f"**Status:** {status}",
        f"**Generated:** {record['timestamp']}",
        f"**Git commit:** `{record.get('git_commit', 'unknown')}`",
        "",
        "## Version identity",
        "",
        f"- Product release: `{record['version']}`",
        f"- Engine contract: `{record['engine_contract']}`",
        f"- WASM engine: `{record['wasm_engine']}`",
        f"- Calendar artifact: `{record['calendar_artifact']}`",
        "",
        "## Certification checks",
        "",
        "| Check | Result |",
        "| --- | --- |",
        f"| Offline seal | {'PASS' if record['offline_seal'] else 'FAIL'} |",
        f"| Installer seal | {'PASS' if record['installer_seal'] else 'FAIL'} |",
        f"| Manifest verified | {'PASS' if record['manifest_verified'] else 'FAIL'} |",
        f"| Artifact scan clean | {'PASS' if record['artifact_scan_clean'] else 'FAIL'} |",
        f"| Reproducibility verified | {'PASS' if record['reproducibility_verified'] else 'FAIL'} |",
        f"| Pytest gate stages | {'PASS' if record.get('pytest_passed') else 'FAIL'} |",
        "",
        "## Warnings",
        "",
    ]
    if record.get("warnings"):
        for warn in record["warnings"]:
            lines.append(f"- {warn}")
    else:
        lines.append("- None")

    lines.extend(["", "## Errors", ""])
    if record.get("errors"):
        for err in record["errors"]:
            lines.append(f"- {err}")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Attachments",
            "",
            "- `release_certification.json` — machine-readable certification record (authority: release/certification.py)",
            "",
        ]
    )
    return "\n".join(lines)


def write_certification(record: dict[str, Any], *, output_dir: Path | None = None) -> tuple[Path, Path]:
    """Sole writer of release_certification.json and RELEASE_REPORT.md."""
    out = output_dir or release_certification_dir()
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "release_certification.json"
    md_path = out / "RELEASE_REPORT.md"
    json_path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(render_release_report_md(record), encoding="utf-8")
    return json_path, md_path


def certify(
    *,
    facts: VerificationFacts | None = None,
    pytest_passed: bool = True,
    write: bool = True,
    include_wasm_parity: bool = False,
    output_dir: Path | None = None,
    dry_run: bool = False,
    sealed_build: bool = False,
) -> CertificationOutcome:
    """Collect facts (if needed), decide certification, optionally emit artifacts."""
    collected = facts or collect_verification_facts(
        include_wasm_parity=include_wasm_parity or sealed_build,
    )
    record = decide_certification(
        collected,
        pytest_passed=pytest_passed,
        dry_run=dry_run,
        sealed_build=sealed_build,
    )
    if write:
        json_path, md_path = write_certification(record, output_dir=output_dir)
        print(f"Certification report -> {json_path.relative_to(ROOT)}")
        print(f"Release report -> {md_path.relative_to(ROOT)}")
    return CertificationOutcome(
        certified=bool(record["certified"]),
        record=record,
        errors=list(record.get("errors", [])),
    )
