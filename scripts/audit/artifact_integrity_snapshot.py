#!/usr/bin/env python3
"""
Phase ARTIFACT-VERIFY-01 — deterministic artifact snapshot (read-only).

Captures SHA256 fingerprints of dist/artifacts/ build outputs.
Does not modify build logic or artifact contents.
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
from buildlib.pyodide_bundle import provenance_path

SCHEMA = "orae-artifact-snapshot/v1"
DEFAULT_SNAPSHOT_PATH = CI_CURRENT / "artifact_snapshot.json"
ENTRY_WEB_DIR = Path("_expo/static/js/web")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _count_files(root: Path) -> int:
    if not root.is_dir():
        return 0
    return sum(1 for path in root.rglob("*") if path.is_file())


def _find_entry_bundles(frontend_root: Path) -> list[str]:
    if not frontend_root.is_dir():
        return []
    return sorted(
        path.relative_to(frontend_root).as_posix()
        for path in frontend_root.rglob("entry-*.js")
        if path.is_file()
    )


def _find_canonical_web_entries(frontend_root: Path) -> list[str]:
    web_dir = frontend_root / ENTRY_WEB_DIR
    if not web_dir.is_dir():
        return []
    return sorted(path.name for path in web_dir.glob("entry-*.js") if path.is_file())


def _desktop_binary_path(desktop_root: Path) -> Path | None:
    for candidate in (
        desktop_root / "tauri" / "OraeAevara.exe",
        desktop_root / "tauri" / "orae-aevara.exe",
        desktop_root / "tauri" / "OraeAevara",
        desktop_root / "tauri" / "orae-aevara",
    ):
        if candidate.is_file():
            return candidate
    return None


def build_snapshot() -> dict[str, Any]:
    """Build a deterministic artifact snapshot from dist/artifacts/."""
    wasm_path = ARTIFACT_WASM_ENGINE
    frontend_root = ARTIFACT_FRONTEND
    desktop_root = ARTIFACT_DESKTOP
    embedded_frontend = desktop_root / "frontend" / "dist"

    wasm_block: dict[str, Any] = {
        "path": _rel(wasm_path),
        "sha256": None,
        "size": None,
        "present": wasm_path.is_file(),
    }
    if wasm_path.is_file():
        wasm_block["sha256"] = sha256_file(wasm_path)
        wasm_block["size"] = wasm_path.stat().st_size

    bundle_path = ARTIFACT_COSMOLOGY_BUNDLE
    pyodide_block: dict[str, Any] = {
        "path": _rel(bundle_path),
        "sha256": None,
        "size": None,
        "provenance_path": _rel(provenance_path()),
        "provenance_present": provenance_path().is_file(),
        "present": bundle_path.is_file(),
    }
    if bundle_path.is_file():
        pyodide_block["sha256"] = sha256_file(bundle_path)
        pyodide_block["size"] = bundle_path.stat().st_size

    frontend_block: dict[str, Any] = {
        "path": _rel(frontend_root),
        "tree_sha256": None,
        "file_count": 0,
        "entry_bundles": [],
        "canonical_web_entries": [],
        "present": frontend_root.is_dir() and any(frontend_root.rglob("*")),
    }
    if frontend_block["present"]:
        frontend_block["tree_sha256"] = sha256_tree(frontend_root)
        frontend_block["file_count"] = _count_files(frontend_root)
        frontend_block["entry_bundles"] = _find_entry_bundles(frontend_root)
        frontend_block["canonical_web_entries"] = _find_canonical_web_entries(frontend_root)

    binary = _desktop_binary_path(desktop_root)
    desktop_block: dict[str, Any] = {
        "path": _rel(desktop_root),
        "tree_sha256": None,
        "binary_path": _rel(binary) if binary else None,
        "binary_sha256": sha256_file(binary) if binary else None,
        "embedded_frontend_path": _rel(embedded_frontend),
        "embedded_frontend_tree_sha256": None,
        "embedded_frontend_matches_canonical": None,
        "present": desktop_root.is_dir() and any(desktop_root.rglob("*")),
    }
    if desktop_block["present"]:
        desktop_block["tree_sha256"] = sha256_tree(desktop_root)
        if embedded_frontend.is_dir() and any(embedded_frontend.rglob("*")):
            embedded_hash = sha256_tree(embedded_frontend)
            desktop_block["embedded_frontend_tree_sha256"] = embedded_hash
            if frontend_block.get("tree_sha256"):
                desktop_block["embedded_frontend_matches_canonical"] = (
                    embedded_hash == frontend_block["tree_sha256"]
                )

    return {
        "schema": SCHEMA,
        "timestamp": _now(),
        "artifacts_root": _rel(ARTIFACTS),
        "wasm": wasm_block,
        "pyodide": pyodide_block,
        "frontend": frontend_block,
        "desktop": desktop_block,
    }


def snapshot_comparable(payload: dict[str, Any]) -> dict[str, Any]:
    """Return snapshot fields used for determinism comparison (no timestamp)."""

    def _strip(block: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in block.items() if key not in {"path", "present"}}

    return {
        "schema": payload.get("schema"),
        "artifacts_root": payload.get("artifacts_root"),
        "wasm": _strip(payload.get("wasm", {})),
        "pyodide": _strip(payload.get("pyodide", {})),
        "frontend": _strip(payload.get("frontend", {})),
        "desktop": _strip(payload.get("desktop", {})),
    }


def write_snapshot(
    payload: dict[str, Any] | None = None,
    *,
    output_path: Path | None = None,
) -> Path:
    path = output_path or DEFAULT_SNAPSHOT_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    data = payload if payload is not None else build_snapshot()
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def load_snapshot(path: Path | None = None) -> dict[str, Any]:
    target = path or DEFAULT_SNAPSHOT_PATH
    if not target.is_file():
        raise FileNotFoundError(f"artifact snapshot not found: {_rel(target)}")
    return json.loads(target.read_text(encoding="utf-8"))


def compare_snapshots(left: dict[str, Any], right: dict[str, Any]) -> list[str]:
    """Compare two snapshots for determinism; return human-readable mismatches."""
    errors: list[str] = []
    left_cmp = snapshot_comparable(left)
    right_cmp = snapshot_comparable(right)
    if left_cmp == right_cmp:
        return errors

    for domain in ("wasm", "pyodide", "frontend", "desktop"):
        if left_cmp.get(domain) != right_cmp.get(domain):
            errors.append(f"{domain} fingerprint mismatch between snapshots")
            left_domain = left_cmp.get(domain, {})
            right_domain = right_cmp.get(domain, {})
            for key in sorted(set(left_domain) | set(right_domain)):
                if left_domain.get(key) != right_domain.get(key):
                    errors.append(
                        f"  {domain}.{key}: {left_domain.get(key)!r} != {right_domain.get(key)!r}"
                    )
    return errors


def run_artifact_snapshot(*, output_path: Path | None = None) -> dict[str, Any]:
    payload = build_snapshot()
    written = write_snapshot(payload, output_path=output_path)
    print(f"artifact_snapshot -> {_rel(written)}")
    return payload


def main() -> int:
    run_artifact_snapshot()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
