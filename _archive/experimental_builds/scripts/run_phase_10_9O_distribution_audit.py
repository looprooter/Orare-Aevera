#!/usr/bin/env python3
"""
Phase 10.9O — Frontend Execution Provenance & Distribution Hardening Audit.

Read-only investigation of which frontend bundle actually executes, how Tauri
resolves assets, why stale bundles survive installation, and whether the
certified chain holds from build → staging → install.

Usage:
  python scripts/run_phase_10_9O_distribution_audit.py
  python scripts/run_phase_10_9O_distribution_audit.py --install-dir "C:\\Program Files\\Orae Aevara"
  python scripts/run_phase_10_9O_distribution_audit.py --staging-dir dist/OraeAevara_staging
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from release.embedded_frontend_cert import resolve_staged_paths
from release.frontend_bundle_hygiene import find_entry_bundles
from release.frontend_provenance import (
    ENTRY_BUNDLE_FILENAME_RE,
    extract_embedded_entry_bundle,
    fpr_path,
    read_fpr,
    read_ter,
    sha256_dist_tree,
    staging_fpr_path,
    staging_ter_path,
)
from release.hash_utils import sha256_file
from release.runtime_identity import RUNTIME_IDENTITY_FILENAME, build_runtime_identity_record

REPORT_PATH = ROOT / "dist" / "ci" / "phase_10_9o_distribution_audit_report.json"
LEGACY_SYMBOLS = ("findNowDayCell", "isCurrentDayCell", "highlightMayanAtomicS")
CANONICAL_SYMBOLS = ("fetchAstCalendarAt", "calendar.ast", "isTodayCellByOrdinal")


@dataclass
class AuditFinding:
    part: str
    check_id: str
    status: str  # pass | warn | fail | info
    message: str
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class AuditReport:
    schema: str = "orae-phase-10-9o-distribution-audit/v1"
    audited_at: str = ""
    ok: bool = True
    findings: list[AuditFinding] = field(default_factory=list)

    def add(self, finding: AuditFinding) -> None:
        self.findings.append(finding)
        if finding.status == "fail":
            self.ok = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema": self.schema,
            "audited_at": self.audited_at,
            "ok": self.ok,
            "summary": {
                "pass": sum(1 for f in self.findings if f.status == "pass"),
                "warn": sum(1 for f in self.findings if f.status == "warn"),
                "fail": sum(1 for f in self.findings if f.status == "fail"),
                "info": sum(1 for f in self.findings if f.status == "info"),
            },
            "findings": [
                {
                    "part": f.part,
                    "check_id": f.check_id,
                    "status": f.status,
                    "message": f.message,
                    "evidence": f.evidence,
                }
                for f in self.findings
            ],
        }


def _scan_entry_bundles(dist_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in find_entry_bundles(dist_dir):
        text = path.read_text(encoding="utf-8", errors="replace")
        rows.append(
            {
                "path": path.relative_to(dist_dir).as_posix(),
                "filename": path.name,
                "sha256": sha256_file(path),
                "has_fetchAstCalendarAt": "fetchAstCalendarAt" in text,
                "has_findNowDayCell": "findNowDayCell" in text,
                "legacy_symbols": [s for s in LEGACY_SYMBOLS if s in text],
                "canonical_symbols": [s for s in CANONICAL_SYMBOLS if s in text],
            }
        )
    return rows


def audit_part_a_executing_frontend(
    report: AuditReport,
    *,
    install_dir: Path | None,
    staging_dir: Path | None,
) -> None:
    part = "A"
    built_dist = ROOT / "frontend" / "dist"
    if built_dist.is_dir() and fpr_path(built_dist).is_file():
        fpr = read_fpr(dist_dir=built_dist)
        report.add(
            AuditFinding(
                part,
                "built_fpr",
                "info",
                "Certified build export FPR",
                {
                    "entry_bundle": fpr.get("entry_bundle"),
                    "entry_bundle_sha256": fpr.get("entry_bundle_sha256"),
                    "dist_tree_sha256": fpr.get("dist_tree_sha256"),
                },
            )
        )

    targets: list[tuple[str, Path]] = []
    if staging_dir and staging_dir.is_dir():
        targets.append(("staging", staging_dir))
    if install_dir and install_dir.is_dir():
        targets.append(("install", install_dir))

    for label, tree in targets:
        dist = tree / "frontend" / "dist"
        exe = tree / "tauri" / ("OraeAevara.exe" if sys.platform == "win32" else "OraeAevara")
        if not exe.is_file():
            report.add(AuditFinding(part, f"{label}_exe", "warn", f"No Tauri binary at {exe}"))
            continue

        try:
            embedded = extract_embedded_entry_bundle(exe)
            embedded_ok = True
        except Exception as exc:  # noqa: BLE001
            embedded = None
            embedded_ok = False
            report.add(
                AuditFinding(part, f"{label}_embed", "fail", f"Cannot extract embedded entry: {exc}")
            )

        disk_entries = _scan_entry_bundles(dist) if dist.is_dir() else []
        fpr_entry = None
        if fpr_path(dist).is_file():
            fpr_entry = read_fpr(dist_dir=dist).get("entry_bundle")

        report.add(
            AuditFinding(
                part,
                f"{label}_executing_frontend",
                "pass" if embedded_ok else "fail",
                (
                    f"{label}: Tauri binary embed is the runtime execution authority "
                    f"(not loose disk copies under frontend/dist)"
                ),
                {
                    "executable": str(exe),
                    "embedded_entry_bundle": embedded,
                    "embedded_exe_sha256": sha256_file(exe),
                    "disk_entry_bundle_count": len(disk_entries),
                    "disk_entry_bundles": disk_entries,
                    "fpr_entry_bundle": fpr_entry,
                    "runtime_asset_path": "tauri embed → tauri.localhost → calendar.html → index entry script",
                },
            )
        )

        if embedded and fpr_entry and embedded != fpr_entry:
            report.add(
                AuditFinding(
                    part,
                    f"{label}_embed_vs_fpr",
                    "fail",
                    f"Embedded entry {embedded} != disk FPR entry {fpr_entry}",
                )
            )


def audit_part_b_resolution_chain(report: AuditReport, install_dir: Path | None) -> None:
    part = "B"
    report.add(
        AuditFinding(
            part,
            "resolution_chain",
            "info",
            "Frontend loading chain (desktop Tauri)",
            {
                "chain": [
                    "OraeAevara.exe (launcher) → tauri/OraeAevara.exe",
                    "Tauri WebView loads embedded frontendDist (NOT Program Files loose files)",
                    "calendar.html (or observatory.html)",
                    "index.html script tag → entry-<hash>.js",
                    "lazy chunks under _expo/static/js/web/",
                    "React mount → CalendarScreen",
                ],
                "authority": "TER embedded_entry_bundle in tauri binary bytes",
                "not_authority": [
                    "Program Files\\frontend\\dist\\ entry-*.js orphans",
                    "AppData cache (offline guard blocks network)",
                ],
            },
        )
    )

    if install_dir and install_dir.is_dir():
        calendar = install_dir / "frontend" / "dist" / "calendar.html"
        if calendar.is_file():
            report.add(
                AuditFinding(
                    part,
                    "calendar_html_exists",
                    "info",
                    "calendar.html present on disk (served from embed at runtime)",
                    {"path": str(calendar), "sha256": sha256_file(calendar)},
                )
            )


def audit_part_c_installer_replacement(report: AuditReport, install_dir: Path | None) -> None:
    part = "C"
    iss = ROOT / "packaging" / "windows" / "OraeAevara.iss"
    iss_text = iss.read_text(encoding="utf-8") if iss.is_file() else ""
    report.add(
        AuditFinding(
            part,
            "install_delete_policy",
            "info",
            "Inno Setup replacement policy",
            {
                "flags_ignoreversion": "recursesubdirs on [Files] — copies new files but may leave orphans",
                "install_delete": (
                    "Phase 10.9O: deletes entire frontend/dist/_expo/static/js/web before install"
                ),
                "prior_failure": (
                    "Wildcard entry-*.js in one folder only; non-recursive; "
                    "does not affect Tauri embed anyway"
                ),
                "iss_has_recursive_web_delete": "_expo/static/js/web" in iss_text,
            },
        )
    )

    if install_dir and install_dir.is_dir():
        dist = install_dir / "frontend" / "dist"
        if dist.is_dir():
            entries = _scan_entry_bundles(dist)
            legacy = [e for e in entries if e["has_findNowDayCell"]]
            canonical = [e for e in entries if e["has_fetchAstCalendarAt"]]
            status = "warn" if len(entries) > 1 else "pass"
            if legacy and not canonical:
                status = "fail"
            report.add(
                AuditFinding(
                    part,
                    "orphan_entry_bundles",
                    status,
                    f"Found {len(entries)} entry bundle(s) on disk after install",
                    {
                        "count": len(entries),
                        "legacy_count": len(legacy),
                        "canonical_count": len(canonical),
                        "entries": entries,
                        "explanation": (
                            "Multiple disk orphans do not change Tauri embed authority, "
                            "but indicate incomplete InstallDelete / ignoreversion orphaning"
                        ),
                    },
                )
            )


def audit_part_d_runtime_identity(
    report: AuditReport,
    *,
    staging_dir: Path | None,
) -> None:
    part = "D"
    mobile = ROOT / "AstroApp" / "assets" / "runtime_identity.json"
    if mobile.is_file():
        doc = json.loads(mobile.read_text(encoding="utf-8"))
        pending = doc.get("build_id") == "dev-unbuilt"
        report.add(
            AuditFinding(
                part,
                "mobile_runtime_identity",
                "warn" if pending else "pass",
                "Mobile bundled runtime_identity.json",
                doc,
            )
        )

    built_dist = ROOT / "frontend" / "dist"
    if built_dist.is_dir() and fpr_path(built_dist).is_file():
        try:
            record = build_runtime_identity_record(dist_dir=built_dist)
            report.add(
                AuditFinding(
                    part,
                    "built_identity_record",
                    "pass",
                    "Build-time runtime identity record (from FPR + aevara_state)",
                    record,
                )
            )
        except Exception as exc:  # noqa: BLE001
            report.add(AuditFinding(part, "built_identity_record", "fail", str(exc)))

    if staging_dir and staging_dir.is_dir():
        identity = staging_dir / "release" / RUNTIME_IDENTITY_FILENAME
        if identity.is_file():
            report.add(
                AuditFinding(
                    part,
                    "staging_runtime_identity",
                    "pass",
                    "Staging release/runtime_identity.json",
                    json.loads(identity.read_text(encoding="utf-8")),
                )
            )


def audit_part_e_hardening_gates(report: AuditReport) -> None:
    part = "E"
    modules = [
        ROOT / "release" / "frontend_bundle_hygiene.py",
        ROOT / "release" / "runtime_identity.py",
        ROOT / "AstroApp" / "src" / "platform" / "runtimeIdentity.ts",
        ROOT / "AstroApp" / "src" / "screens" / "RuntimeIdentityScreen.tsx",
    ]
    for path in modules:
        report.add(
            AuditFinding(
                part,
                f"module_{path.stem}",
                "pass" if path.is_file() else "fail",
                f"Hardening module present: {path.relative_to(ROOT)}",
            )
        )


def run_audit(*, install_dir: Path | None, staging_dir: Path | None) -> AuditReport:
    report = AuditReport(audited_at=datetime.now(timezone.utc).isoformat())
    if staging_dir is None:
        default_staging = ROOT / "dist" / "OraeAevara_staging"
        if default_staging.is_dir():
            staging_dir = default_staging
    audit_part_a_executing_frontend(report, install_dir=install_dir, staging_dir=staging_dir)
    audit_part_b_resolution_chain(report, install_dir)
    audit_part_c_installer_replacement(report, install_dir)
    audit_part_d_runtime_identity(report, staging_dir=staging_dir)
    audit_part_e_hardening_gates(report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase 10.9O distribution provenance audit")
    parser.add_argument("--install-dir", type=Path, default=None)
    parser.add_argument("--staging-dir", type=Path, default=None)
    parser.add_argument("--report", type=Path, default=REPORT_PATH)
    args = parser.parse_args()

    report = run_audit(install_dir=args.install_dir, staging_dir=args.staging_dir)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8")

    print(f"Phase 10.9O audit: {'PASS' if report.ok else 'FAIL'}")
    print(f"Report -> {args.report.relative_to(ROOT)}")
    for finding in report.findings:
        if finding.status in ("fail", "warn"):
            print(f"  [{finding.status.upper()}] {finding.part}/{finding.check_id}: {finding.message}")

    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
