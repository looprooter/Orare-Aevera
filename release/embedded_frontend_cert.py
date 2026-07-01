"""
Phase 9.5 — embedded frontend certification (FPR + TER parity).

Certifies that live frontend/dist, the Tauri executable embed, and certified WASM
form a single deterministic artifact chain. Uses existing FPR + TER formats only.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from release.frontend_provenance import (
    ProvenanceError,
    read_fpr,
    read_ter,
    sha256_dist_tree,
    staging_ter_path,
    verify_embed_parity,
    verify_tree_embed_parity,
)
from release.hash_utils import sha256_file
from release.installer_assets import assert_certified_wasm_matches_freeze_lock

CERT_SCHEMA = "orae-embedded-frontend-certification/v1"
RUNTIME_WASM_REL = Path("assets") / "wasm" / "engine.wasm"


def runtime_wasm_path(dist_dir: Path) -> Path:
    return dist_dir / RUNTIME_WASM_REL


def collect_embedded_frontend_fingerprint(
    *,
    dist_dir: Path,
    exe_path: Path,
    ter_file: Path | None = None,
) -> dict[str, Any]:
    """Return certification fingerprint using FPR + TER (no new hash format)."""
    fpr = read_fpr(dist_dir=dist_dir)
    ter_path = ter_file or exe_path.parent / ".orae-tauri-embed-stamp.json"
    ter = read_ter(ter_path)
    live_tree = sha256_dist_tree(dist_dir)
    frontend_dist_hash = fpr["dist_tree_sha256"]
    embedded_frontend_hash = ter["frontend_provenance_dist_tree_sha256"]
    cert_wasm_hash = assert_certified_wasm_matches_freeze_lock()
    wasm_file = runtime_wasm_path(dist_dir)
    frontend_wasm_hash = sha256_file(wasm_file) if wasm_file.is_file() else None

    tree_match = (
        frontend_dist_hash == embedded_frontend_hash == live_tree
    )
    wasm_match = frontend_wasm_hash == cert_wasm_hash if frontend_wasm_hash else False

    return {
        "schema": CERT_SCHEMA,
        "frontend_dist_hash": frontend_dist_hash,
        "embedded_frontend_hash": embedded_frontend_hash,
        "live_frontend_dist_hash": live_tree,
        "entry_bundle": fpr.get("entry_bundle"),
        "embedded_entry_bundle": ter.get("embedded_entry_bundle"),
        "cargo_binary_sha256": ter.get("cargo_binary_sha256"),
        "certified_wasm_sha256": cert_wasm_hash,
        "frontend_runtime_wasm_sha256": frontend_wasm_hash,
        "match": tree_match and wasm_match,
        "tree_match": tree_match,
        "wasm_match": wasm_match,
    }


def verify_embedded_frontend_certification(
    *,
    dist_dir: Path,
    exe_path: Path,
    ter_file: Path | None = None,
    package_tree: Path | None = None,
) -> tuple[bool, list[str], dict[str, Any]]:
    """
    Verify embedded frontend certification.

    Returns (ok, errors, fingerprint).
    """
    errors: list[str] = []

    try:
        fingerprint = collect_embedded_frontend_fingerprint(
            dist_dir=dist_dir,
            exe_path=exe_path,
            ter_file=ter_file,
        )
    except ProvenanceError as exc:
        return False, [str(exc)], {"schema": CERT_SCHEMA, "match": False}

    errors.extend(
        verify_embed_parity(
            dist_dir=dist_dir,
            exe_path=exe_path,
            ter_file=ter_file,
        )
    )

    cert_wasm_hash = fingerprint["certified_wasm_sha256"]
    wasm_file = runtime_wasm_path(dist_dir)
    if not wasm_file.is_file():
        errors.append(f"missing runtime WASM path: {RUNTIME_WASM_REL.as_posix()}")
    elif fingerprint["frontend_runtime_wasm_sha256"] != cert_wasm_hash:
        errors.append(
            "frontend/dist runtime WASM != certified dist/wasm/engine.wasm "
            f"({fingerprint['frontend_runtime_wasm_sha256']} != {cert_wasm_hash})"
        )

    if package_tree is not None:
        errors.extend(verify_tree_embed_parity(package_tree))

    if not fingerprint["match"]:
        if not fingerprint["tree_match"]:
            errors.append(
                "embedded frontend tree hash != live frontend/dist tree hash "
                f"({fingerprint['embedded_frontend_hash']} != {fingerprint['live_frontend_dist_hash']})"
            )
        if not fingerprint["wasm_match"]:
            errors.append("frontend/dist runtime WASM does not match freeze lock certified WASM")

    # Deduplicate while preserving order
    seen: set[str] = set()
    deduped: list[str] = []
    for err in errors:
        if err not in seen:
            seen.add(err)
            deduped.append(err)

    ok = not deduped and fingerprint["match"]
    return ok, deduped, fingerprint


def assert_embedded_frontend_certified(
    *,
    dist_dir: Path,
    exe_path: Path,
    ter_file: Path | None = None,
    package_tree: Path | None = None,
) -> dict[str, Any]:
    ok, errors, fingerprint = verify_embedded_frontend_certification(
        dist_dir=dist_dir,
        exe_path=exe_path,
        ter_file=ter_file,
        package_tree=package_tree,
    )
    if not ok:
        raise ProvenanceError(
            "embedded frontend certification failed:\n  " + "\n  ".join(errors)
        )
    return fingerprint


def resolve_staged_paths(package_tree: Path) -> tuple[Path, Path, Path | None]:
    """Return (staged_dist, tauri_exe, ter_file) for an installer/desktop tree."""
    import sys

    bin_name = "OraeAevara.exe" if sys.platform == "win32" else "OraeAevara"
    exe = package_tree / "tauri" / bin_name
    dist = package_tree / "frontend" / "dist"
    ter = staging_ter_path(package_tree) if staging_ter_path(package_tree).is_file() else None
    return dist, exe, ter


def write_certification_report(path: Path, fingerprint: dict[str, Any], *, errors: list[str]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        **fingerprint,
        "ok": fingerprint.get("match", False) and not errors,
        "errors": errors,
    }
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path
