"""Phase 26D.2 — machine-readable and human release certification reports."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from release.constants import ROOT, product_release_version, read_engine_version_constants
from release.installer_seal import InstallerSealResult, verify as verify_installer_seal
from release.offline_seal import SealCheckResult, discover_release_version_roots, verify_all_release_trees
from release.reproducibility_verify import ReproducibilityResult


def release_certification_dir() -> Path:
    return ROOT / "dist" / "release"


def build_certification_report(
    *,
    offline: SealCheckResult | None = None,
    reproducibility: ReproducibilityResult | None = None,
    runtime_purity_ok: bool | None = None,
    installer: InstallerSealResult | None = None,
    skipped_checks: list[str] | None = None,
) -> dict[str, Any]:
    constants = read_engine_version_constants()
    offline_result = offline or verify_all_release_trees()
    if reproducibility is not None:
        repro_result = reproducibility
    else:
        repro_result = ReproducibilityResult(
            ok=False,
            warnings=["reproducibility not evaluated — run verify_release_reproducibility.py"],
        )
    installer_result = installer or verify_installer_seal()

    version_roots = discover_release_version_roots()
    platforms: list[str] = []
    for tree in version_roots:
        platforms.extend(
            p for p in offline_result.platforms_present if p not in platforms
        )

    manifest_verified = offline_result.manifest_verified
    signature_verified = offline_result.signature_verified

    warnings = list(offline_result.warnings)
    warnings.extend(repro_result.warnings)
    warnings.extend(installer_result.warnings)
    if skipped_checks:
        warnings.extend(f"skipped: {name}" for name in skipped_checks)

    report: dict[str, Any] = {
        "release": constants["product_release_version"] or product_release_version(),
        "engine_contract": constants["engine_contract_version"],
        "wasm_engine": constants["wasm_engine_version"],
        "calendar_artifact_id": constants["calendar_artifact_id"],
        "offline_seal": offline_result.ok,
        "installer_seal": installer_result.ok if installer_result.checked else True,
        "manifest_verified": manifest_verified,
        "signature_verified": signature_verified,
        "runtime_purity": runtime_purity_ok if runtime_purity_ok is not None else not offline_result.forbidden_hits,
        "build_reproducible": repro_result.ok,
        "platforms_present": platforms,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "warnings": warnings,
        "errors": offline_result.errors + repro_result.errors + installer_result.errors,
    }
    report["certified"] = (
        report["offline_seal"]
        and report["installer_seal"]
        and report["manifest_verified"]
        and report["signature_verified"]
        and report["runtime_purity"]
        and report["build_reproducible"]
        and not report["errors"]
    )
    return report


def render_release_report_md(report: dict[str, Any]) -> str:
    status = "CERTIFIED" if report.get("certified") else "NOT CERTIFIED"
    lines = [
        f"# Orae Aevara Release Report — v{report['release']}",
        "",
        f"**Status:** {status}",
        f"**Generated:** {report['generated_at']}",
        "",
        "## Version identity",
        "",
        f"- Product release: `{report['release']}`",
        f"- Engine contract: `{report['engine_contract']}`",
        f"- WASM engine: `{report['wasm_engine']}`",
        f"- Calendar artifact: `{report['calendar_artifact_id']}`",
        "",
        "## Certification checks",
        "",
        "| Check | Result |",
        "| --- | --- |",
        f"| Offline seal | {'PASS' if report['offline_seal'] else 'FAIL'} |",
        f"| Installer seal | {'PASS' if report['installer_seal'] else 'FAIL'} |",
        f"| Manifest verified | {'PASS' if report['manifest_verified'] else 'FAIL'} |",
        f"| Signature verified | {'PASS' if report['signature_verified'] else 'FAIL'} |",
        f"| Runtime purity | {'PASS' if report['runtime_purity'] else 'FAIL'} |",
        f"| Build reproducible | {'PASS' if report['build_reproducible'] else 'FAIL'} |",
        "",
        "## Platforms built",
        "",
    ]
    if report.get("platforms_present"):
        for platform in report["platforms_present"]:
            lines.append(f"- {platform}")
    else:
        lines.append("- _(none detected in dist/release/)_")

    lines.extend(["", "## Warnings", ""])
    if report.get("warnings"):
        for warn in report["warnings"]:
            lines.append(f"- {warn}")
    else:
        lines.append("- None")

    lines.extend(["", "## Errors", ""])
    if report.get("errors"):
        for err in report["errors"]:
            lines.append(f"- {err}")
    else:
        lines.append("- None")

    lines.extend(
        [
            "",
            "## Attachments",
            "",
            "- `release_certification.json` — machine-readable certification record",
            "- `manifest.json` / `signature.txt` — release integrity (under versioned tree)",
            "",
        ]
    )
    return "\n".join(lines)


def write_certification_artifacts(
    report: dict[str, Any],
    *,
    output_dir: Path | None = None,
) -> tuple[Path, Path]:
    out = output_dir or release_certification_dir()
    out.mkdir(parents=True, exist_ok=True)
    json_path = out / "release_certification.json"
    md_path = out / "RELEASE_REPORT.md"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md_path.write_text(render_release_report_md(report), encoding="utf-8")
    return json_path, md_path
