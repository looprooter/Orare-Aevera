#!/usr/bin/env python3
"""
Phase CLEAN-16 — artifact cleanup and repository simplification.

Implements CLEAN-15 audit actions only. No V2, no behavior changes to protected systems.
"""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

ARCHIVE_RUNTIME = ROOT / "_archive" / "legacy_runtime"
ARCHIVE_RELEASE = ROOT / "_archive" / "installer_pipeline_v1" / "release" / "clean_16_legacy"
CI_DIR = ROOT / "dist" / "ci"

V1_SIDECARS = (
    ".orae-frontend-provenance.json",
    "install_manifest.json",
    "runtime_identity.json",
)

DIST_ARCHIVE_TARGETS = (
    "dist/OraeAevara_staging",
    "dist/windows",
    "dist/release/v1.0.1",
)

RELEASE_KEEP = frozenset(
    {
        "__init__.py",
        "v1_retired.py",
        "wasm_copy.py",
        "hash_utils.py",
        "constants.py",
        "artifact_scan.py",
        "frontend_export_lock.py",
    }
)

RELEASE_ARCHIVE = (
    "aevara_state.py",
    "artifact_contract.py",
    "artifact_signer.py",
    "build_provenance_gate.py",
    "canonical_install.py",
    "certification.py",
    "certification_report.py",
    "embedded_frontend_cert.py",
    "frontend_bake_sync.py",
    "frontend_bundle_hygiene.py",
    "frontend_provenance.py",
    "gate_stages.py",
    "install_manifest.py",
    "installer_assets.py",
    "installer_config.py",
    "installer_seal.py",
    "manifest_builder.py",
    "manifest_verify.py",
    "offline_seal.py",
    "release_tree.py",
    "reproducibility_lock.py",
    "reproducibility_verify.py",
    "runtime_identity.py",
    "wasmtime_guard.py",
    "wasm_sync.py",
)


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def remove_v1_sidecars() -> list[str]:
    removed: list[str] = []
    scan_roots = [
        ROOT / "frontend" / "dist",
        ROOT / "dist",
        ROOT / "AstroApp" / "assets",
    ]
    for base in scan_roots:
        if not base.is_dir():
            continue
        for name in V1_SIDECARS:
            for path in base.rglob(name):
                if path.is_file():
                    print(f"removing sidecar: {_rel(path)}")
                    path.unlink()
                    removed.append(_rel(path))
    return removed


def archive_release_modules() -> list[str]:
    archived: list[str] = []
    ARCHIVE_RELEASE.mkdir(parents=True, exist_ok=True)
    release_dir = ROOT / "release"
    for name in RELEASE_ARCHIVE:
        src = release_dir / name
        if not src.is_file():
            continue
        dest = ARCHIVE_RELEASE / name
        print(f"archiving release module: release/{name}")
        shutil.move(str(src), str(dest))
        archived.append(f"release/{name}")
    return archived


def archive_dist_trees() -> list[str]:
    archived: list[str] = []
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest_root = ARCHIVE_RUNTIME / stamp
    for rel in DIST_ARCHIVE_TARGETS:
        src = ROOT / rel.replace("/", "\\")
        if not src.exists():
            continue
        dest = dest_root / Path(rel).name
        if rel == "dist/release/v1.0.1":
            dest = dest_root / "release_v1.0.1"
        print(f"archiving: {rel} -> {_rel(dest)}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(src), str(dest))
        archived.append(rel)
    return archived


def verify_minimal_imports() -> list[str]:
    errors: list[str] = []
    modules = [
        "release.wasm_copy",
        "release.hash_utils",
        "release.artifact_scan",
        "release.frontend_export_lock",
        "release.v1_retired",
    ]
    for mod in modules:
        try:
            __import__(mod)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"import {mod}: {exc}")
    return errors


def main() -> int:
    print("Phase CLEAN-16 — artifact cleanup...\n")

    removed_sidecars = remove_v1_sidecars()
    archived_modules = archive_release_modules()
    archived_dist = archive_dist_trees()

    import_errors = verify_minimal_imports()

    from artifact_forensics import run_all_audits
    from repository_forensics import build_forensics_report, write_forensics_outputs

    audit_paths = run_all_audits()
    forensics_paths = write_forensics_outputs(build_forensics_report(), ci_dir=CI_DIR)

    remaining_release = sorted(p.name for p in (ROOT / "release").glob("*.py"))

    report = {
        "schema": "orae-clean-16-report/v1",
        "timestamp": _now(),
        "removed_sidecars": removed_sidecars,
        "archived_release_modules": archived_modules,
        "archived_dist_trees": archived_dist,
        "archived_dist_destination": _rel(ARCHIVE_RUNTIME),
        "archived_release_destination": _rel(ARCHIVE_RELEASE),
        "renamed_files": [
            {"from": "release/wasm_sync.py", "to": "release/wasm_copy.py"},
            {"from": "scripts/build_release_all.py", "to": "scripts/build_project.py (alias kept)"},
        ],
        "release_modules_remaining": remaining_release,
        "import_verification_errors": import_errors,
        "unknown_items_deferred": [
            "release/__init__.py — kept (package marker)",
            "Legacy scripts (ci_release_gate, build_linux_*) still reference archived modules — not in minimal chain",
        ],
        "audit_outputs": {k: _rel(v) for k, v in {**audit_paths, **forensics_paths}.items()},
    }

    report_path = CI_DIR / "clean_16_report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    cleanup_path = CI_DIR / "cleanup_report.json"
    cleanup_path.write_text(
        json.dumps(
            {
                "schema": "orae-clean-16-cleanup-report/v1",
                "timestamp": _now(),
                "phase": "CLEAN-16",
                "report": _rel(report_path),
                "summary": {
                    "sidecars_removed": len(removed_sidecars),
                    "modules_archived": len(archived_modules),
                    "dist_trees_archived": len(archived_dist),
                },
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"\nclean_16_report -> {_rel(report_path)}")
    if import_errors:
        print("IMPORT VERIFICATION FAILED:", file=sys.stderr)
        for err in import_errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    print("Phase CLEAN-16 complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
