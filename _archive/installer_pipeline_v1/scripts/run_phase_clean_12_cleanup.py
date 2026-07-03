#!/usr/bin/env python3
"""
Phase CLEAN-12 — controlled cleanup: delete DEAD artifacts, archive SHADOW installs, validate.

Does NOT modify CALENDAR/, COSMOLOGY/, or canonical runtime source logic.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from audit_shadow_references import ARCHIVE_CANDIDATES, DEAD_DIR_NAMES, build_truth_map

ARCHIVE_ROOT = ROOT / "_archive" / "legacy_runtime"


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _delete_dead(truth_dead: list[dict], *, dry_run: bool) -> list[str]:
    deleted: list[str] = []
    seen: set[str] = set()

    for item in truth_dead:
        rel = item.get("path", "")
        if not rel or rel in seen:
            continue
        seen.add(rel)
        path = ROOT / rel.replace("/", "\\")
        if not path.exists():
            continue
        print(f"{'would delete' if dry_run else 'deleting'}: {rel}")
        if not dry_run:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        deleted.append(rel)

    # Explicit dead frontend export trees
    for dir_name in DEAD_DIR_NAMES:
        target = ROOT / "frontend" / dir_name
        rel = _rel(target)
        if target.is_dir() and rel not in seen:
            print(f"{'would delete' if dry_run else 'deleting'}: {rel}")
            if not dry_run:
                shutil.rmtree(target)
            deleted.append(rel)

    return deleted


def _archive_shadow(*, dry_run: bool, force: bool) -> list[str]:
    archived: list[str] = []
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    for rel in ARCHIVE_CANDIDATES:
        src = ROOT / rel.replace("/", "\\")
        if not src.exists():
            continue
        dest = ARCHIVE_ROOT / stamp / Path(rel).name
        print(f"{'would archive' if dry_run else 'archiving'}: {rel} -> {_rel(dest)}")
        if dry_run:
            archived.append(rel)
            continue
        if not force:
            print(f"  skip (use --force to archive): {rel}", file=sys.stderr)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(src), str(dest))
        archived.append(rel)

    return archived


def _validate_installation_integrity() -> tuple[bool, list[str]]:
    errors: list[str] = []
    dist = ROOT / "frontend" / "dist"
    fpr = dist / ".orae-frontend-provenance.json"
    if not fpr.is_file():
        errors.append("missing frontend/dist/.orae-frontend-provenance.json")
        return False, errors

    fpr_data = json.loads(fpr.read_text(encoding="utf-8"))
    certified_entry = fpr_data.get("entry_bundle")
    web_dir = dist / "_expo" / "static" / "js" / "web"
    if web_dir.is_dir():
        entries = sorted(web_dir.glob("entry-*.js"))
        if len(entries) != 1:
            errors.append(f"expected 1 entry bundle in frontend/dist, found {len(entries)}")
        elif certified_entry and entries[0].name != certified_entry:
            errors.append(f"entry on disk {entries[0].name} != FPR {certified_entry}")
    else:
        errors.append("missing frontend/dist/_expo/static/js/web")

    staging = ROOT / "dist" / "OraeAevara_staging"
    if staging.is_dir():
        from release.install_manifest import validate_staged_installation

        errors.extend(validate_staged_installation(staging))

    return len(errors) == 0, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase CLEAN-12 controlled cleanup")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="Required to archive shadow install trees")
    parser.add_argument(
        "--skip-archive",
        action="store_true",
        help="Only delete DEAD artifacts; do not archive",
    )
    parser.add_argument(
        "--report",
        type=Path,
        default=ROOT / "dist" / "ci" / "cleanup_report.json",
    )
    args = parser.parse_args()

    truth = build_truth_map()
    truth_path = ROOT / "dist" / "ci" / "truth_map.json"
    truth_path.parent.mkdir(parents=True, exist_ok=True)
    truth_path.write_text(json.dumps(truth.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")

    deleted = _delete_dead(truth.dead, dry_run=args.dry_run)
    archived: list[str] = []
    if not args.skip_archive:
        archived = _archive_shadow(dry_run=args.dry_run, force=args.force or args.dry_run)

    ok, integrity_errors = _validate_installation_integrity()

    shadow_symbols = [
        item for item in truth.shadow if item.get("kind") == "non_canonical_ast_resolver"
    ]
    active_paths = sorted({item.get("path") for item in truth.active if item.get("path")})

    report = {
        "schema": "orae-clean-12-cleanup-report/v1",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "dry_run": args.dry_run,
        "deleted": deleted,
        "archived": archived,
        "shadow_logic": shadow_symbols,
        "active_canonical_paths": active_paths[:50],
        "truth_map_path": _rel(truth_path),
        "integrity_ok": ok,
        "integrity_errors": integrity_errors,
        "counts": {
            "active": len(truth.active),
            "shadow": len(truth.shadow),
            "dead": len(truth.dead),
            "unknown": len(truth.unknown),
        },
    }

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"cleanup report -> {args.report.relative_to(ROOT)}")

    if not ok:
        print("installation integrity check FAILED:", file=sys.stderr)
        for err in integrity_errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    print("Phase CLEAN-12 cleanup complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
