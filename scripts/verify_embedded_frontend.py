#!/usr/bin/env python3
"""
Phase 9.5 — embedded frontend certification gate.

Verifies live frontend/dist == TER embedded tree (FPR + TER parity) and that
frontend/dist/assets/wasm/engine.wasm matches certified dist/wasm/engine.wasm.

Hard failure on any mismatch — no auto-fix.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from release.embedded_frontend_cert import (  # noqa: E402
    resolve_staged_paths,
    verify_embedded_frontend_certification,
    write_certification_report,
)
from release.frontend_provenance import ProvenanceError  # noqa: E402

DEFAULT_DIST = ROOT / "frontend" / "dist"
DEFAULT_REPORT = ROOT / "dist" / "ci" / "embedded_frontend_certification.json"


def _default_exe() -> Path | None:
    from tauri_bundle import find_tauri_cargo_binary, tauri_cargo_release_dir

    exe = find_tauri_cargo_binary()
    if exe is not None:
        return exe
    cargo = tauri_cargo_release_dir()
    for name in ("OraeAevara.exe", "orae-aevara.exe", "OraeAevara", "orae-aevara"):
        candidate = cargo / name
        if candidate.is_file():
            return candidate
    return None


def _default_ter(exe: Path | None) -> Path | None:
    if exe is None:
        return None
    from release.frontend_provenance import ter_path
    from tauri_bundle import tauri_cargo_release_dir

    candidates = (
        ter_path(tauri_cargo_release_dir()),
        ter_path(exe.parent),
    )
    for path in candidates:
        if path.is_file():
            return path
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify embedded frontend certification (FPR + TER)")
    parser.add_argument(
        "--dist-dir",
        type=Path,
        default=DEFAULT_DIST,
        help="Live frontend export directory (default: frontend/dist)",
    )
    parser.add_argument(
        "--exe",
        type=Path,
        default=None,
        help="Tauri release binary (default: cargo release binary)",
    )
    parser.add_argument(
        "--ter",
        type=Path,
        default=None,
        help="Tauri embed stamp JSON (default: cargo .orae-tauri-embed-stamp.json)",
    )
    parser.add_argument(
        "--package-tree",
        type=Path,
        default=None,
        help="Optional installer/desktop tree (validates staged copy + TER in release/)",
    )
    parser.add_argument(
        "--write-report",
        type=Path,
        default=DEFAULT_REPORT,
        help="Write certification JSON report (default: dist/ci/embedded_frontend_certification.json)",
    )
    parser.add_argument("--no-report", action="store_true")
    args = parser.parse_args()

    dist_dir = args.dist_dir.resolve()
    package_tree = args.package_tree.resolve() if args.package_tree else None

    if package_tree is not None and package_tree.is_dir():
        staged_dist, staged_exe, staged_ter = resolve_staged_paths(package_tree)
        if not dist_dir.is_dir():
            dist_dir = staged_dist
        exe = args.exe.resolve() if args.exe else staged_exe
        ter_file = args.ter.resolve() if args.ter else staged_ter
    else:
        exe = args.exe.resolve() if args.exe else _default_exe()
        ter_file = args.ter.resolve() if args.ter else _default_ter(exe)

    if exe is None or not exe.is_file():
        print("EMBEDDED_FRONTEND_CERTIFICATION_FAILED: Tauri binary missing", file=sys.stderr)
        return 1
    if not dist_dir.is_dir():
        print(f"EMBEDDED_FRONTEND_CERTIFICATION_FAILED: missing {dist_dir}", file=sys.stderr)
        return 1

    try:
        ok, errors, fingerprint = verify_embedded_frontend_certification(
            dist_dir=dist_dir,
            exe_path=exe,
            ter_file=ter_file,
            package_tree=package_tree,
        )
    except ProvenanceError as exc:
        print(f"EMBEDDED_FRONTEND_CERTIFICATION_FAILED: {exc}", file=sys.stderr)
        return 1

    if not args.no_report and args.write_report:
        write_certification_report(args.write_report.resolve(), fingerprint, errors=errors)

    print(
        json.dumps(
            {
                "frontend_dist_hash": fingerprint.get("frontend_dist_hash"),
                "embedded_frontend_hash": fingerprint.get("embedded_frontend_hash"),
                "match": fingerprint.get("match"),
                "errors": errors,
            },
            indent=2,
        )
    )

    if ok:
        print("EMBEDDED_FRONTEND_CERTIFICATION_OK")
        return 0

    print("EMBEDDED_FRONTEND_CERTIFICATION_FAILED", file=sys.stderr)
    for err in errors:
        print(f"  x {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
