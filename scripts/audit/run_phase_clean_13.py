#!/usr/bin/env python3
"""
Phase CLEAN-13 — repository forensics, topology audit, legacy collapse.

Does NOT modify production logic (CALENDAR, COSMOLOGY, calendar.ast, WASM, Tauri runtime, etc.).
Preserves Installer Pipeline V1 scripts for reference.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from repository_forensics import (
    ACTIVE_ARTIFACT_PATHS,
    ARCHIVE_CANDIDATES,
    build_forensics_report,
    write_forensics_outputs,
)

ARCHIVE_ROOT = ROOT / "_archive"
LEGACY_RUNTIME = ARCHIVE_ROOT / "legacy_runtime"
PIPELINE_V1_ARCHIVE = ARCHIVE_ROOT / "installer_pipeline_v1"
CI_DIR = ROOT / "dist" / "ci"


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _delete_pycache(*, dry_run: bool) -> list[str]:
    deleted: list[str] = []
    for path in ROOT.rglob("__pycache__"):
        if not path.is_dir():
            continue
        if any(part in {".git", "node_modules", ".venv"} for part in path.parts):
            continue
        rel = _rel(path)
        print(f"{'would delete' if dry_run else 'deleting'} cache: {rel}")
        if not dry_run:
            shutil.rmtree(path, ignore_errors=True)
        deleted.append(rel)
    return deleted


def _delete_safe_caches(cache_report: dict, *, dry_run: bool) -> list[str]:
    deleted: list[str] = []
    for rel in cache_report.get("recommended_deletions", []):
        if rel == "**/__pycache__":
            deleted.extend(_delete_pycache(dry_run=dry_run))
            continue
        path = ROOT / rel.replace("/", "\\")
        if not path.exists():
            continue
        print(f"{'would delete' if dry_run else 'deleting'} cache: {rel}")
        if not dry_run:
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        deleted.append(rel)
    return deleted


def _archive_historical(*, dry_run: bool, force: bool) -> list[str]:
    archived: list[str] = []
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest_root = LEGACY_RUNTIME / stamp

    for rel in ARCHIVE_CANDIDATES:
        src = ROOT / rel.replace("/", "\\")
        if not src.exists():
            continue
        dest = dest_root / Path(rel).name
        print(f"{'would archive' if dry_run else 'archiving'}: {rel} -> {_rel(dest)}")
        if dry_run:
            archived.append(rel)
            continue
        if not force:
            print(f"  skip (use --force): {rel}", file=sys.stderr)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(src), str(dest))
        archived.append(rel)

    return archived


def _preserve_pipeline_v1_reference(*, dry_run: bool) -> None:
    """Document Installer Pipeline V1 — scripts remain in place; write archive pointer."""
    PIPELINE_V1_ARCHIVE.mkdir(parents=True, exist_ok=True)
    readme = PIPELINE_V1_ARCHIVE / "README.md"
    content = """# Installer Pipeline V1 (preserved reference)

Phase CLEAN-13 frozen this pipeline for historical reference. **Do not delete** the V1 scripts.

## Canonical entrypoint

`scripts/build_windows_installer.py`

## Pipeline chain

1. `scripts/stage_mobile_wasm.py`
2. `scripts/build_static_frontend.py --runtime-mode release`
3. `release/install_manifest.py` → `write_embedded_install_manifest`
4. `scripts/build_tauri_release.py`
5. `scripts/build_orae_aevara_package.py`
6. `scripts/build_orae_aevara_exe.py`
7. `release/runtime_identity.py`, `release/build_provenance_gate.py`
8. `packaging/windows/OraeAevara.iss` (Inno Setup)

## Documentation

- `docs/ORAE_AEVARA_BUILD_PIPELINE.md`
- `docs/PROJECT_TOPOLOGY.md`
- `dist/ci/dependency_graph.json` → `installer_pipeline_v1`

Installer Pipeline V2 must be built on a clean foundation **after** CLEAN-13 completes.
"""
    if dry_run:
        print(f"would write: {_rel(readme)}")
    else:
        readme.write_text(content, encoding="utf-8")
        print(f"pipeline v1 reference -> {_rel(readme)}")


def _verify_active_artifacts() -> tuple[bool, list[str]]:
    errors: list[str] = []
    for rel in ACTIVE_ARTIFACT_PATHS:
        path = ROOT / rel.replace("/", "\\")
        if not path.exists():
            errors.append(f"missing active artifact: {rel}")
    # Single entry bundle in canonical frontend/dist
    web_dir = ROOT / "frontend" / "dist" / "_expo" / "static" / "js" / "web"
    if web_dir.is_dir():
        entries = sorted(web_dir.glob("entry-*.js"))
        if len(entries) != 1:
            errors.append(f"expected 1 entry bundle in frontend/dist, found {len(entries)}")
    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase CLEAN-13 repository forensics and cleanup")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Required to archive historical trees")
    parser.add_argument("--skip-cache", action="store_true", help="Skip cache deletion")
    parser.add_argument("--skip-archive", action="store_true", help="Skip historical archival")
    parser.add_argument(
        "--report",
        type=Path,
        default=CI_DIR / "cleanup_report.json",
    )
    args = parser.parse_args()

    print("Phase CLEAN-13 — building forensic inventory...")
    report = build_forensics_report()
    forensics_paths = write_forensics_outputs(report, ci_dir=CI_DIR)

    deleted_caches: list[str] = []
    if not args.skip_cache:
        deleted_caches = _delete_safe_caches(report.cache_report, dry_run=args.dry_run)

    archived: list[str] = []
    if not args.skip_archive:
        archived = _archive_historical(dry_run=args.dry_run, force=args.force or args.dry_run)

    _preserve_pipeline_v1_reference(dry_run=args.dry_run)

    ok, artifact_errors = _verify_active_artifacts()

    cleanup_report = {
        "schema": "orae-clean-13-cleanup-report/v1",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "dry_run": args.dry_run,
        "phase": "CLEAN-13",
        "forensics_outputs": {k: _rel(v) for k, v in forensics_paths.items()},
        "deleted_caches": deleted_caches,
        "archived": archived,
        "active_artifacts_ok": ok,
        "active_artifact_errors": artifact_errors,
        "inventory_summary": {
            "total_items": len(report.inventory),
            "by_category": _count_by(report.inventory, "category"),
            "by_disposition": _count_by(report.inventory, "recommended_disposition"),
        },
        "duplicate_system_count": len(report.duplicate_systems),
        "installer_pipeline_v1_preserved": True,
        "production_logic_modified": False,
    }

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(cleanup_report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"cleanup report -> {_rel(args.report)}")

    if not ok:
        print("active artifact verification FAILED:", file=sys.stderr)
        for err in artifact_errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    print("Phase CLEAN-13 complete.")
    return 0


def _count_by(items, attr: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        key = getattr(item, attr)
        counts[key] = counts.get(key, 0) + 1
    return counts


if __name__ == "__main__":
    raise SystemExit(main())
