"""Phase 10.9Q — mandatory build provenance gate before installer creation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from release.frontend_bake_sync import assert_baked_identity_in_entry
from release.frontend_bundle_hygiene import assert_single_entry_bundle, verify_frontend_dist_hygiene
from release.frontend_provenance import (
    ProvenanceError,
    extract_embedded_entry_bundle,
    extract_entry_bundle_from_index,
    fpr_path,
    read_fpr,
    read_ter,
    sha256_dist_tree,
    staging_fpr_path,
    staging_ter_path,
    ter_path,
)
from release.hash_utils import sha256_file
from release.runtime_identity import MOBILE_RUNTIME_IDENTITY, RUNTIME_IDENTITY_FILENAME


@dataclass
class ProvenanceGateReport:
    ok: bool = True
    checks: list[dict[str, Any]] = field(default_factory=list)
    hashes: dict[str, str] = field(default_factory=dict)

    def fail(self, check_id: str, message: str, **evidence: Any) -> None:
        self.ok = False
        self.checks.append(
            {"check_id": check_id, "status": "fail", "message": message, "evidence": evidence}
        )

    def pass_(self, check_id: str, message: str, **evidence: Any) -> None:
        self.checks.append(
            {"check_id": check_id, "status": "pass", "message": message, "evidence": evidence}
        )


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def assert_build_provenance_gate(
    *,
    dist_dir: Path,
    tauri_exe: Path | None = None,
    package_tree: Path | None = None,
) -> ProvenanceGateReport:
    """Verify all certification artifacts agree. Raises ProvenanceError on mismatch."""
    report = ProvenanceGateReport()
    errors: list[str] = []

    if not fpr_path(dist_dir).is_file():
        raise ProvenanceError(f"build provenance gate: missing FPR at {fpr_path(dist_dir)}")

    fpr = read_fpr(dist_dir=dist_dir)
    entry = fpr["entry_bundle"]
    report.hashes["fpr_entry_bundle_sha256"] = fpr["entry_bundle_sha256"]
    report.hashes["fpr_dist_tree_sha256"] = fpr["dist_tree_sha256"]

    live_tree = sha256_dist_tree(dist_dir)
    report.hashes["live_dist_tree_sha256"] = live_tree
    if live_tree != fpr.get("dist_tree_sha256"):
        errors.append(
            f"live frontend/dist tree != FPR dist_tree_sha256 ({live_tree} != {fpr.get('dist_tree_sha256')})"
        )
    else:
        report.pass_("live_fpr_tree", "live dist tree matches FPR")

    if not MOBILE_RUNTIME_IDENTITY.is_file():
        errors.append(f"missing {MOBILE_RUNTIME_IDENTITY}")
    else:
        identity = _read_json(MOBILE_RUNTIME_IDENTITY)
        report.hashes["identity_frontend_bundle_sha256"] = identity.get(
            "frontend_bundle_sha256", ""
        )
        if identity.get("frontend_bundle") != entry:
            errors.append(
                f"runtime_identity.frontend_bundle != FPR ({identity.get('frontend_bundle')} != {entry})"
            )
        else:
            report.pass_("identity_vs_fpr", "runtime_identity matches FPR entry_bundle", entry=entry)
        if identity.get("frontend_bundle_sha256") != fpr.get("entry_bundle_sha256"):
            errors.append("runtime_identity.frontend_bundle_sha256 != FPR")
        if identity.get("frontend_dist_tree_sha256") != fpr.get("dist_tree_sha256"):
            errors.append("runtime_identity.frontend_dist_tree_sha256 != FPR dist tree")

    dist_identity = dist_dir / RUNTIME_IDENTITY_FILENAME
    if dist_identity.is_file():
        dist_id = _read_json(dist_identity)
        if dist_id.get("frontend_bundle") != entry:
            errors.append("frontend/dist/runtime_identity.json != FPR entry_bundle")
    else:
        errors.append(f"missing {dist_identity}")

    for html_name in ("index.html", "calendar.html", "observatory.html"):
        html = dist_dir / html_name
        if not html.is_file():
            errors.append(f"missing {html_name}")
            continue
        ref = extract_entry_bundle_from_index(html)
        if ref != entry:
            errors.append(f"{html_name} references {ref} != FPR {entry}")
        else:
            report.pass_(f"html_{html_name}", f"{html_name} entry ref matches FPR", ref=ref)

    try:
        verify_frontend_dist_hygiene(dist_dir)
        report.pass_("frontend_hygiene", "single entry, canonical symbols, chunks present")
    except ProvenanceError as exc:
        errors.append(str(exc))

    try:
        assert_baked_identity_in_entry(dist_dir)
        report.pass_("baked_entry_identity", "compiled entry JS matches FPR + runtime_identity")
    except ProvenanceError as exc:
        errors.append(f"baked entry: {exc}")

    only_entry = assert_single_entry_bundle(dist_dir)
    if only_entry != entry:
        errors.append(f"disk entry {only_entry} != FPR {entry}")

    if tauri_exe is not None and tauri_exe.is_file():
        embedded = extract_embedded_entry_bundle(tauri_exe)
        report.hashes["tauri_binary_sha256"] = sha256_file(tauri_exe)
        report.hashes["embedded_entry_bundle"] = embedded
        if embedded != entry:
            errors.append(f"Tauri embed {embedded} != FPR {entry}")
        else:
            report.pass_("tauri_embed", "Tauri binary embed matches FPR", embedded=embedded)

        ter_file = (
            staging_ter_path(package_tree)
            if package_tree is not None and staging_ter_path(package_tree).is_file()
            else ter_path(tauri_exe.parent)
        )
        if ter_file.is_file():
            ter = read_ter(ter_file)
            if ter.get("embedded_entry_bundle") != entry:
                errors.append("TER embedded_entry_bundle != FPR")
            if ter.get("frontend_provenance_dist_tree_sha256") != fpr.get("dist_tree_sha256"):
                errors.append("TER dist tree != FPR")
            if ter.get("cargo_binary_sha256") != sha256_file(tauri_exe):
                errors.append("TER binary sha != tauri exe")
            else:
                report.pass_("ter_parity", "TER matches FPR and tauri binary")

    if package_tree is not None:
        staged_dist = package_tree / "frontend" / "dist"
        if not staged_dist.is_dir():
            errors.append("missing package staging frontend/dist")
        else:
            src_tree = sha256_dist_tree(dist_dir)
            staged_tree = sha256_dist_tree(staged_dist)
            report.hashes["staging_frontend_dist_tree_sha256"] = staged_tree
            if src_tree != staged_tree:
                errors.append(
                    f"staging frontend/dist tree != workspace ({staged_tree} != {src_tree})"
                )
            else:
                report.pass_("staging_byte_parity", "staging frontend/dist matches workspace")

        staging_fpr = staging_fpr_path(package_tree)
        if staging_fpr.is_file():
            sfpr = _read_json(staging_fpr)
            if sfpr.get("entry_bundle") != entry:
                errors.append("staging release FPR != workspace FPR entry")

    if errors:
        for msg in errors:
            report.fail("provenance_gate", msg)
        raise ProvenanceError(
            "build provenance gate failed:\n  " + "\n  ".join(errors)
        )

    report.pass_("provenance_gate", "all certification artifacts agree", entry_bundle=entry)
    return report


def write_provenance_gate_report(path: Path, report: ProvenanceGateReport) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": "orae-build-provenance-gate/v1",
        "ok": report.ok,
        "hashes": report.hashes,
        "checks": report.checks,
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
