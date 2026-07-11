#!/usr/bin/env python3
"""
Phase ARTIFACT-VERIFY-01 — artifact validation (read-only).

Validates dist/artifacts/ structure and consistency against artifact_snapshot.json.
Does not modify build outputs.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_layout import (
    ARTIFACT_COSMOLOGY_BUNDLE,
    ARTIFACT_DESKTOP,
    ARTIFACT_FRONTEND,
    ARTIFACT_WASM,
    ARTIFACT_WASM_ENGINE,
    ARTIFACTS,
    CI_CURRENT,
)
from buildlib.hash_utils import sha256_file, sha256_tree
from buildlib.pyodide_bundle import COSMOLOGY_BUNDLE_FILENAME

from artifact_integrity_snapshot import (
    DEFAULT_SNAPSHOT_PATH,
    _desktop_binary_path,
    _find_canonical_web_entries,
    _find_entry_bundles,
    build_snapshot,
    load_snapshot,
)

SCHEMA = "orae-artifact-validation/v1"
DEFAULT_REPORT_PATH = CI_CURRENT / "artifact_validation_report.json"
ALLOWED_ARTIFACT_DIRS = frozenset({"wasm", "pyodide", "frontend", "desktop", "unified"})


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def validate_artifacts(
    *,
    snapshot: dict[str, Any] | None = None,
    reference: dict[str, Any] | None = None,
) -> tuple[list[str], list[str], dict[str, Any]]:
    """Return (errors, warnings, check_details)."""
    errors: list[str] = []
    warnings: list[str] = []
    checks: dict[str, Any] = {}

    live = snapshot if snapshot is not None else build_snapshot()
    ref = reference
    if ref is None and DEFAULT_SNAPSHOT_PATH.is_file():
        try:
            ref = load_snapshot()
        except (OSError, json.JSONDecodeError):
            ref = None

    # --- dist/artifacts/ structure ---
    if not ARTIFACTS.is_dir():
        errors.append(f"missing artifacts root: {_rel(ARTIFACTS)}")
    else:
        top_dirs = {p.name for p in ARTIFACTS.iterdir() if p.is_dir()}
        top_files = [p.name for p in ARTIFACTS.iterdir() if p.is_file()]
        orphans = sorted(top_dirs - ALLOWED_ARTIFACT_DIRS)
        checks["artifacts_top_level"] = {
            "dirs": sorted(top_dirs),
            "files": top_files,
            "orphan_dirs": orphans,
        }
        if orphans:
            errors.append(f"orphan directories under dist/artifacts/: {orphans}")
        if top_files:
            errors.append(f"unexpected files at dist/artifacts/ root: {top_files}")

    # --- WASM ---
    wasm_path = ARTIFACT_WASM_ENGINE
    checks["wasm"] = {"path": _rel(wasm_path), "present": wasm_path.is_file()}
    if not wasm_path.is_file():
        errors.append(f"missing canonical WASM: {_rel(wasm_path)}")
    else:
        live_hash = sha256_file(wasm_path)
        checks["wasm"]["sha256"] = live_hash
        engine_wasm_files = sorted(
            p.relative_to(ARTIFACT_WASM).as_posix()
            for p in ARTIFACT_WASM.rglob("engine*.wasm")
            if p.is_file()
        )
        checks["wasm"]["engine_wasm_files"] = engine_wasm_files
        if len(engine_wasm_files) != 1 or engine_wasm_files[0] != "engine.wasm":
            errors.append(
                f"expected exactly one engine.wasm under dist/artifacts/wasm/, "
                f"found: {engine_wasm_files}"
            )
        if ref and ref.get("wasm", {}).get("sha256") and live_hash != ref["wasm"]["sha256"]:
            errors.append(
                f"WASM SHA256 mismatch vs snapshot: live={live_hash} "
                f"snapshot={ref['wasm']['sha256']}"
            )

    # --- Pyodide cosmology bundle ---
    bundle_path = ARTIFACT_COSMOLOGY_BUNDLE
    checks["pyodide"] = {"path": _rel(bundle_path), "present": bundle_path.is_file()}
    if not bundle_path.is_file():
        errors.append(f"missing canonical cosmology bundle: {_rel(bundle_path)}")
    else:
        live_bundle_hash = sha256_file(bundle_path)
        checks["pyodide"]["sha256"] = live_bundle_hash
        checks["pyodide"]["size"] = bundle_path.stat().st_size
        if ref and ref.get("pyodide", {}).get("sha256") and live_bundle_hash != ref["pyodide"]["sha256"]:
            errors.append(
                f"cosmology bundle SHA256 mismatch vs snapshot: live={live_bundle_hash} "
                f"snapshot={ref['pyodide']['sha256']}"
            )

    # --- Frontend ---
    frontend_root = ARTIFACT_FRONTEND
    checks["frontend"] = {"path": _rel(frontend_root)}
    if not frontend_root.is_dir() or not any(frontend_root.rglob("*")):
        errors.append(f"missing frontend export: {_rel(frontend_root)}")
    else:
        entry_bundles = _find_entry_bundles(frontend_root)
        web_entries = _find_canonical_web_entries(frontend_root)
        root_js = sorted(p.name for p in frontend_root.glob("*.js") if p.is_file())
        live_tree = sha256_tree(frontend_root)
        file_count = sum(1 for _ in frontend_root.rglob("*") if _.is_file())

        checks["frontend"].update(
            {
                "tree_sha256": live_tree,
                "file_count": file_count,
                "entry_bundles": entry_bundles,
                "canonical_web_entries": web_entries,
                "root_js_files": root_js,
            }
        )

        if len(entry_bundles) != 1:
            errors.append(
                f"expected exactly one entry-*.js in frontend tree, found {len(entry_bundles)}: "
                f"{entry_bundles}"
            )
        if len(web_entries) != 1:
            errors.append(
                f"expected exactly one canonical web entry bundle, found {len(web_entries)}: "
                f"{web_entries}"
            )
        if len(entry_bundles) == 1 and len(web_entries) == 1:
            if not entry_bundles[0].endswith(web_entries[0]):
                errors.append(
                    f"canonical web entry {web_entries[0]} not aligned with entry_bundles "
                    f"{entry_bundles}"
                )
        if root_js:
            errors.append(f"unexpected JS files at frontend root: {root_js}")

        wasm_asset = frontend_root / "assets" / "wasm" / "engine.wasm"
        checks["frontend"]["wasm_asset"] = _rel(wasm_asset)
        if not wasm_asset.is_file():
            errors.append(f"missing frontend WASM asset: {_rel(wasm_asset)}")

        bundle_asset = frontend_root / "artifacts" / "pyodide" / COSMOLOGY_BUNDLE_FILENAME
        checks["frontend"]["cosmology_bundle_asset"] = _rel(bundle_asset)
        if not bundle_asset.is_file():
            errors.append(f"missing frontend cosmology bundle: {_rel(bundle_asset)}")
        elif bundle_path.is_file() and sha256_file(bundle_asset) != sha256_file(bundle_path):
            errors.append("frontend cosmology bundle SHA does not match canonical pyodide artifact")

        if ref:
            ref_front = ref.get("frontend", {})
            if ref_front.get("tree_sha256") and live_tree != ref_front["tree_sha256"]:
                errors.append("frontend tree_sha256 mismatch vs snapshot")
            if ref_front.get("file_count") is not None and file_count != ref_front["file_count"]:
                errors.append(
                    f"frontend file_count mismatch: live={file_count} "
                    f"snapshot={ref_front['file_count']}"
                )
            if ref_front.get("entry_bundles") and entry_bundles != ref_front["entry_bundles"]:
                errors.append(
                    f"frontend entry_bundles mismatch: live={entry_bundles} "
                    f"snapshot={ref_front['entry_bundles']}"
                )

    # --- Desktop ---
    desktop_root = ARTIFACT_DESKTOP
    embedded = desktop_root / "frontend" / "dist"
    checks["desktop"] = {"path": _rel(desktop_root)}
    if not desktop_root.is_dir() or not any(desktop_root.rglob("*")):
        errors.append(f"missing desktop bundle: {_rel(desktop_root)}")
    else:
        live_tree = sha256_tree(desktop_root)
        binary = _desktop_binary_path(desktop_root)
        checks["desktop"]["tree_sha256"] = live_tree
        checks["desktop"]["binary_path"] = _rel(binary) if binary else None
        if binary is None:
            errors.append("desktop Tauri binary missing under dist/artifacts/desktop/tauri/")
        else:
            checks["desktop"]["binary_sha256"] = sha256_file(binary)

        if not embedded.is_dir() or not any(embedded.rglob("*")):
            errors.append(f"missing embedded frontend: {_rel(embedded)}")
        else:
            embedded_hash = sha256_tree(embedded)
            checks["desktop"]["embedded_frontend_tree_sha256"] = embedded_hash
            if frontend_root.is_dir() and any(frontend_root.rglob("*")):
                canonical_hash = sha256_tree(frontend_root)
                if embedded_hash != canonical_hash:
                    errors.append(
                        "embedded desktop frontend tree does not match canonical "
                        "dist/artifacts/frontend/"
                    )

            extra_frontend_roots = [
                _rel(path)
                for path in desktop_root.rglob("index.html")
                if path.is_file()
                and path.parent != embedded
                and path.parent.name == "dist"
            ]
            if extra_frontend_roots:
                errors.append(
                    f"unexpected extra frontend copies under desktop: {extra_frontend_roots}"
                )

        if ref:
            ref_desk = ref.get("desktop", {})
            if ref_desk.get("tree_sha256") and live_tree != ref_desk["tree_sha256"]:
                errors.append("desktop tree_sha256 mismatch vs snapshot")
            ref_bin = ref_desk.get("binary_sha256")
            live_bin = checks["desktop"].get("binary_sha256")
            if ref_bin and live_bin and live_bin != ref_bin:
                errors.append("desktop binary_sha256 mismatch vs snapshot")

    return errors, warnings, checks


def write_validation_report(
    errors: list[str],
    warnings: list[str],
    checks: dict[str, Any],
    *,
    output_path: Path | None = None,
) -> Path:
    path = output_path or DEFAULT_REPORT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": SCHEMA,
        "timestamp": _now(),
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def run_artifact_validation(
    *,
    snapshot_path: Path | None = None,
    report_path: Path | None = None,
    fail_on_error: bool = True,
) -> dict[str, Any]:
    reference = None
    if snapshot_path and snapshot_path.is_file():
        reference = json.loads(snapshot_path.read_text(encoding="utf-8"))
    elif DEFAULT_SNAPSHOT_PATH.is_file():
        reference = load_snapshot()

    live = build_snapshot()
    errors, warnings, checks = validate_artifacts(snapshot=live, reference=reference)
    report_path_written = write_validation_report(
        errors, warnings, checks, output_path=report_path
    )
    print(f"artifact_validation_report -> {_rel(report_path_written)}")
    if errors:
        print("ARTIFACT_VALIDATION_FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  x {err}", file=sys.stderr)
        if fail_on_error:
            raise RuntimeError(f"artifact validation failed ({len(errors)} error(s))")
    else:
        print("ARTIFACT_VALIDATION_OK")
    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "checks": checks,
        "report_path": _rel(report_path_written),
    }


def main() -> int:
    try:
        run_artifact_validation()
    except RuntimeError:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
