"""Phase 26D.2 — machine-readable and human release certification reports."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from release.constants import ROOT, product_release_version, read_engine_version_constants
from release.offline_seal import SealCheckResult, discover_release_version_roots, verify_all_release_trees
from release.reproducibility_verify import ReproducibilityResult, verify_release_reproducibility


def release_certification_dir() -> Path:
    return ROOT / "dist" / "release"


def _installer_seal_ok() -> tuple[bool, list[str], list[str]]:
    import sys

    sys_path = ROOT / "scripts"
    if str(sys_path) not in sys.path:
        sys.path.insert(0, str(sys_path))
    from release.installer_config import desktop_tauri_output_dir, windows_staging_dir
    from tauri_bundle import verify_installer_seal

    errors: list[str] = []
    warnings: list[str] = []
    checked = False
    for label, path in (
        ("desktop-tauri", desktop_tauri_output_dir()),
        ("windows-staging", windows_staging_dir()),
    ):
        if not path.is_dir():
            continue
        checked = True
        for err in verify_installer_seal(path):
            errors.append(f"{label}: {err}")

    if not checked:
        for tree in discover_release_version_roots():
            desktop = tree / "desktop-tauri"
            if desktop.is_dir():
                checked = True
                from release.offline_seal import _verify_desktop_tree_seal

                for err in _verify_desktop_tree_seal(desktop, label="desktop-tauri"):
                    errors.append(err)

    if not checked:
        warnings.append("installer seal: no staging trees present (skipped)")
        return True, errors, warnings
    return not errors, errors, warnings


def build_certification_report(
    *,
    offline: SealCheckResult | None = None,
    reproducibility: ReproducibilityResult | None = None,
    runtime_purity_ok: bool | None = None,
    skipped_checks: list[str] | None = None,
) -> dict[str, Any]:
    constants = read_engine_version_constants()
    offline_result = offline or verify_all_release_trees()
    repro_result = reproducibility or verify_release_reproducibility(include_wasm_parity=False)
    installer_ok, installer_errors, installer_warnings = _installer_seal_ok()

    version_roots = discover_release_version_roots()
    platforms: list[str] = []
    for tree in version_roots:
        platforms.extend(
            p for p in offline_result.platforms_present if p not in platforms
        )

    manifest_verified = not any("manifest" in e.lower() or "signature" in e.lower() for e in offline_result.errors)
    signature_verified = not any("signature" in e.lower() for e in offline_result.errors)

    warnings = list(offline_result.warnings)
    warnings.extend(repro_result.warnings)
    warnings.extend(installer_warnings)
    if skipped_checks:
        warnings.extend(f"skipped: {name}" for name in skipped_checks)

    report: dict[str, Any] = {
        "release": constants["product_release_version"] or product_release_version(),
        "engine_contract": constants["engine_contract_version"],
        "wasm_engine": constants["wasm_engine_version"],
        "calendar_artifact_id": constants["calendar_artifact_id"],
        "offline_seal": offline_result.ok,
        "installer_seal": installer_ok,
        "manifest_verified": manifest_verified,
        "signature_verified": signature_verified,
        "runtime_purity": runtime_purity_ok if runtime_purity_ok is not None else not offline_result.forbidden_hits,
        "build_reproducible": repro_result.ok,
        "platforms_present": platforms,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "warnings": warnings,
        "errors": offline_result.errors + repro_result.errors + installer_errors,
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
