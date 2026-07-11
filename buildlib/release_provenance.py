"""
Frontend ↔ Tauri embed provenance (FPR + TER).

Build-time witness records for export identity, embedded bundle identity, and parity gates.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from buildlib.hash_utils import sha256_file

FPR_SCHEMA = "orae-frontend-provenance/v1"
TER_SCHEMA = "orae-tauri-embed-stamp/v1"
FPR_FILENAME = ".orae-frontend-provenance.json"
TER_FILENAME = ".orae-tauri-embed-stamp.json"
TAURI_BUILD_COMMAND = "npm exec tauri build"

ENTRY_BUNDLE_RE = re.compile(r"entry-[a-f0-9]{32}\.js")
ENTRY_BUNDLE_FILENAME_RE = re.compile(r"entry-[a-f0-9]{32}\.js")

IGNORE_DIR_NAMES = frozenset({"__pycache__", ".git", ".pytest_cache"})
TREE_EXCLUDE_FILENAMES = frozenset(
    {
        FPR_FILENAME,
        "runtime_identity.json",
        "install_manifest.json",
        # Product-layer release witness overlaid after FPR/TER (OBS-3G2-B).
        "release.lock.json",
    }
)


class ProvenanceError(RuntimeError):
    """Hard failure — build must not continue."""


def fpr_path(dist_dir: Path) -> Path:
    return dist_dir / FPR_FILENAME


def ter_path(cargo_release_dir: Path) -> Path:
    return cargo_release_dir / TER_FILENAME


def extract_entry_bundle_from_html(html: str) -> str:
    matches = ENTRY_BUNDLE_RE.findall(html)
    if not matches:
        raise ProvenanceError("index.html missing entry-<hash>.js script reference")
    unique = sorted(set(matches))
    if len(unique) != 1:
        raise ProvenanceError(f"index.html has multiple entry bundles: {unique}")
    return unique[0]


def extract_entry_bundle_from_index(index_html: Path) -> str:
    if not index_html.is_file():
        raise ProvenanceError(f"missing index.html: {index_html}")
    return extract_entry_bundle_from_html(index_html.read_text(encoding="utf-8", errors="replace"))


def resolve_entry_js_path(dist_dir: Path, entry_bundle: str) -> Path:
    candidates = [
        dist_dir / "_expo" / "static" / "js" / "web" / entry_bundle,
        *dist_dir.rglob(entry_bundle),
    ]
    seen: list[Path] = []
    for path in candidates:
        if path.is_file() and path not in seen:
            seen.append(path)
    if len(seen) == 1:
        return seen[0]
    if not seen:
        raise ProvenanceError(f"entry bundle file not found under {dist_dir}: {entry_bundle}")
    raise ProvenanceError(f"ambiguous entry bundle paths for {entry_bundle}: {seen}")


def _iter_dist_files(dist_dir: Path) -> list[Path]:
    files: list[Path] = []
    for path in dist_dir.rglob("*"):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(dist_dir).parts
        if any(part in IGNORE_DIR_NAMES for part in rel_parts):
            continue
        if path.name in TREE_EXCLUDE_FILENAMES:
            continue
        files.append(path)
    return files


def sha256_dist_tree(dist_dir: Path) -> str:
    """Deterministic tree hash excluding the FPR file itself."""
    if not dist_dir.is_dir():
        raise ProvenanceError(f"frontend dist directory missing: {dist_dir}")
    digest = hashlib.sha256()
    for path in sorted(_iter_dist_files(dist_dir), key=lambda p: p.relative_to(dist_dir).as_posix()):
        rel = path.relative_to(dist_dir).as_posix()
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def read_fpr(path: Path | None = None, *, dist_dir: Path | None = None) -> dict[str, Any]:
    target = path or fpr_path(dist_dir)  # type: ignore[arg-type]
    if not target.is_file():
        raise ProvenanceError(f"FPR missing: {target}")
    data = json.loads(target.read_text(encoding="utf-8"))
    if data.get("schema") != FPR_SCHEMA:
        raise ProvenanceError(f"unsupported FPR schema in {target}")
    return data


def write_fpr(dist_dir: Path, *, runtime_mode: str) -> Path:
    index_html = dist_dir / "index.html"
    entry_bundle = extract_entry_bundle_from_index(index_html)
    entry_js = resolve_entry_js_path(dist_dir, entry_bundle)
    record = {
        "schema": FPR_SCHEMA,
        "entry_bundle": entry_bundle,
        "entry_bundle_sha256": sha256_file(entry_js),
        "dist_tree_sha256": sha256_dist_tree(dist_dir),
        "index_html_sha256": sha256_file(index_html),
        "runtime_mode": runtime_mode,
    }
    out = fpr_path(dist_dir)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out


def read_ter(path: Path | None = None, *, cargo_release_dir: Path | None = None) -> dict[str, Any]:
    target = path or ter_path(cargo_release_dir)  # type: ignore[arg-type]
    if not target.is_file():
        raise ProvenanceError(f"TER missing: {target}")
    data = json.loads(target.read_text(encoding="utf-8"))
    if data.get("schema") != TER_SCHEMA:
        raise ProvenanceError(f"unsupported TER schema in {target}")
    return data


def extract_embedded_entry_bundle(exe_path: Path) -> str:
    if not exe_path.is_file():
        raise ProvenanceError(f"Tauri binary missing: {exe_path}")
    data = exe_path.read_bytes()
    matches = ENTRY_BUNDLE_FILENAME_RE.findall(data.decode("latin-1"))
    unique = sorted(set(matches))
    if not unique:
        raise ProvenanceError(f"no embedded entry-<hash>.js found in {exe_path}")
    if len(unique) != 1:
        raise ProvenanceError(f"multiple embedded entry bundles in {exe_path}: {unique}")
    return unique[0]


def write_ter(
    exe_path: Path,
    fpr: dict[str, Any],
    *,
    cargo_release_dir: Path,
    tauri_build_command: str = TAURI_BUILD_COMMAND,
) -> Path:
    embedded = extract_embedded_entry_bundle(exe_path)
    if embedded != fpr["entry_bundle"]:
        raise ProvenanceError(
            f"post-build embed mismatch: exe has {embedded}, FPR has {fpr['entry_bundle']}"
        )
    record = {
        "schema": TER_SCHEMA,
        "cargo_binary_sha256": sha256_file(exe_path),
        "embedded_entry_bundle": embedded,
        "frontend_provenance_dist_tree_sha256": fpr["dist_tree_sha256"],
        "tauri_build_command": tauri_build_command,
    }
    out = ter_path(cargo_release_dir)
    out.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return out


def needs_tauri_rebuild(
    fpr: dict[str, Any],
    ter: dict[str, Any] | None,
    exe_path: Path | None,
) -> bool:
    if ter is None:
        return True
    if exe_path is None or not exe_path.is_file():
        return True
    if ter.get("embedded_entry_bundle") != fpr.get("entry_bundle"):
        return True
    if ter.get("frontend_provenance_dist_tree_sha256") != fpr.get("dist_tree_sha256"):
        return True
    if ter.get("cargo_binary_sha256") != sha256_file(exe_path):
        return True
    return False


def verify_embed_parity(
    *,
    dist_dir: Path,
    exe_path: Path,
    ter_file: Path | None = None,
    staged_dist_dir: Path | None = None,
) -> list[str]:
    """Return errors; empty list means parity holds."""
    errors: list[str] = []
    try:
        fpr = read_fpr(dist_dir=dist_dir)
    except ProvenanceError as exc:
        return [str(exc)]

    ter_path_resolved = ter_file or ter_path(exe_path.parent)
    try:
        ter = read_ter(ter_path_resolved)
    except ProvenanceError as exc:
        return [str(exc)]

    try:
        index_entry = extract_entry_bundle_from_index(dist_dir / "index.html")
    except ProvenanceError as exc:
        errors.append(str(exc))
        index_entry = None

    try:
        embedded = extract_embedded_entry_bundle(exe_path)
    except ProvenanceError as exc:
        errors.append(str(exc))
        embedded = None

    if index_entry and index_entry != fpr.get("entry_bundle"):
        errors.append(
            f"index.html entry {index_entry} != FPR entry_bundle {fpr.get('entry_bundle')}"
        )

    if embedded and embedded != fpr.get("entry_bundle"):
        errors.append(f"embedded entry {embedded} != FPR entry_bundle {fpr.get('entry_bundle')}")

    if ter.get("embedded_entry_bundle") != fpr.get("entry_bundle"):
        errors.append(
            "TER.embedded_entry_bundle != FPR.entry_bundle "
            f"({ter.get('embedded_entry_bundle')} != {fpr.get('entry_bundle')})"
        )

    if ter.get("frontend_provenance_dist_tree_sha256") != fpr.get("dist_tree_sha256"):
        errors.append(
            "TER.frontend_provenance_dist_tree_sha256 != FPR.dist_tree_sha256 "
            f"({ter.get('frontend_provenance_dist_tree_sha256')} != {fpr.get('dist_tree_sha256')})"
        )

    if ter.get("cargo_binary_sha256") != sha256_file(exe_path):
        errors.append("TER.cargo_binary_sha256 does not match current Tauri binary")

    live_tree_hash = sha256_dist_tree(dist_dir)
    if live_tree_hash != fpr.get("dist_tree_sha256"):
        errors.append(
            f"live frontend/dist tree hash != FPR.dist_tree_sha256 ({live_tree_hash} != {fpr.get('dist_tree_sha256')})"
        )

    if staged_dist_dir is not None:
        staged_hash = sha256_dist_tree(staged_dist_dir)
        if staged_hash != fpr.get("dist_tree_sha256"):
            errors.append(
                f"staged frontend/dist tree hash != FPR.dist_tree_sha256 ({staged_hash} != {fpr.get('dist_tree_sha256')})"
            )

    return errors


def assert_embed_parity(**kwargs: Any) -> None:
    errors = verify_embed_parity(**kwargs)
    if errors:
        raise ProvenanceError("frontend/embed provenance mismatch:\n  " + "\n  ".join(errors))
