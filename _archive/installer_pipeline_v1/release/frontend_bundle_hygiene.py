"""Phase 10.9O — frontend bundle hygiene (single entry, no orphans)."""

from __future__ import annotations

import re
from pathlib import Path

from release.frontend_provenance import (
    ENTRY_BUNDLE_FILENAME_RE,
    ProvenanceError,
    extract_entry_bundle_from_index,
    fpr_path,
    read_fpr,
)

ENTRY_GLOB = "entry-*.js"


def find_entry_bundles(dist_dir: Path) -> list[Path]:
    if not dist_dir.is_dir():
        raise ProvenanceError(f"frontend dist missing: {dist_dir}")
    return sorted(dist_dir.rglob(ENTRY_GLOB), key=lambda p: p.as_posix())


def assert_single_entry_bundle(dist_dir: Path) -> str:
    """Require exactly one entry-*.js under frontend/dist."""
    entries = find_entry_bundles(dist_dir)
    if not entries:
        raise ProvenanceError(f"no {ENTRY_GLOB} found under {dist_dir}")
    if len(entries) != 1:
        rels = [p.relative_to(dist_dir).as_posix() for p in entries]
        raise ProvenanceError(
            f"expected exactly one {ENTRY_GLOB} under frontend/dist, found {len(entries)}: {rels}"
        )
    name = entries[0].name
    if not ENTRY_BUNDLE_FILENAME_RE.fullmatch(name):
        raise ProvenanceError(f"invalid entry bundle filename: {name}")
    return name


def assert_index_html_entry_alignment(dist_dir: Path) -> None:
    index_entry = extract_entry_bundle_from_index(dist_dir / "index.html")
    only = assert_single_entry_bundle(dist_dir)
    if only != index_entry:
        raise ProvenanceError(
            f"orphan entry bundle on disk: file={only!r} index={index_entry!r}"
        )
    fpr_file = fpr_path(dist_dir)
    if fpr_file.is_file():
        fpr_entry = read_fpr(dist_dir=dist_dir).get("entry_bundle")
        if index_entry != fpr_entry:
            raise ProvenanceError(
                f"index.html entry {index_entry!r} != FPR entry_bundle {fpr_entry!r}"
            )


def assert_no_stale_authority_symbols(dist_dir: Path) -> None:
    """Reject legacy interval-based AST UI symbols in the certified entry bundle."""
    entry_name = assert_single_entry_bundle(dist_dir)
    entry_path = next(dist_dir.rglob(entry_name))
    text = entry_path.read_text(encoding="utf-8", errors="replace")
    forbidden = ("findNowDayCell", "isCurrentDayCell", "highlightMayanAtomicS")
    hits = [sym for sym in forbidden if sym in text]
    if hits:
        raise ProvenanceError(
            f"legacy AST UI symbols in {entry_path.relative_to(dist_dir)}: {hits}"
        )
    required = ("fetchAstCalendarAt", "calendar.ast", "isTodayCellByOrdinal")
    missing = [sym for sym in required if sym not in text]
    if missing:
        raise ProvenanceError(
            f"canonical AST UI symbols missing from {entry_path.relative_to(dist_dir)}: {missing}"
        )


def assert_referenced_chunks_exist(dist_dir: Path) -> None:
    """Every lazy chunk referenced by index.html or the entry bundle must exist on disk."""
    entry_name = assert_single_entry_bundle(dist_dir)
    entry_path = next(dist_dir.rglob(entry_name))
    entry_text = entry_path.read_text(encoding="utf-8", errors="replace")
    index_text = (dist_dir / "index.html").read_text(encoding="utf-8", errors="replace")
    combined = index_text + "\n" + entry_text
    refs = set(re.findall(r"([a-zA-Z][a-zA-Z0-9_-]*-[a-f0-9]{8,32}\.js)", combined))
    refs.discard(entry_name)
    refs = {ref for ref in refs if not ref.startswith("entry-")}
    missing: list[str] = []
    for ref in sorted(refs):
        if not any(dist_dir.rglob(ref)):
            missing.append(ref)
    if missing:
        raise ProvenanceError(f"entry bundle references missing chunks: {missing}")


def purge_orphan_entry_bundles(dist_dir: Path) -> list[str]:
    """Remove stale entry-*.js files not referenced by index.html (pre-embed cleanup)."""
    index_entry = extract_entry_bundle_from_index(dist_dir / "index.html")
    removed: list[str] = []
    for path in find_entry_bundles(dist_dir):
        if path.name != index_entry:
            rel = path.relative_to(dist_dir).as_posix()
            path.unlink()
            removed.append(rel)
    return removed


def verify_frontend_dist_hygiene(dist_dir: Path) -> None:
    assert_index_html_entry_alignment(dist_dir)
    assert_no_stale_authority_symbols(dist_dir)
    assert_referenced_chunks_exist(dist_dir)


def patch_export_wasm_manifest(dist_dir: Path, *, include_dist_tree: bool = True) -> Path:
    """Attach certified frontend provenance to export wasmManifest.json."""
    import json

    manifest_path = dist_dir / "assets" / "wasmManifest.json"
    if not manifest_path.is_file():
        raise ProvenanceError(f"missing export wasmManifest: {manifest_path}")
    fpr = read_fpr(dist_dir=dist_dir)
    doc = json.loads(manifest_path.read_text(encoding="utf-8"))
    doc["frontend_entry_bundle"] = fpr["entry_bundle"]
    doc["frontend_entry_bundle_sha256"] = fpr["entry_bundle_sha256"]
    if include_dist_tree:
        doc["frontend_dist_tree_sha256"] = fpr["dist_tree_sha256"]
    manifest_path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest_path


def sync_mobile_wasm_manifest_from_fpr(dist_dir: Path) -> Path:
    """Mirror certified frontend fields into AstroApp/assets/wasmManifest.json."""
    import json
    import shutil

    from release.constants import ROOT
    from release.frontend_provenance import (
        extract_entry_bundle_from_index,
        resolve_entry_js_path,
    )
    from release.hash_utils import sha256_file

    entry_bundle = extract_entry_bundle_from_index(dist_dir / "index.html")
    entry_js = resolve_entry_js_path(dist_dir, entry_bundle)
    fpr = {
        "entry_bundle": entry_bundle,
        "entry_bundle_sha256": sha256_file(entry_js),
        "dist_tree_sha256": read_fpr(dist_dir=dist_dir).get("dist_tree_sha256")
        if fpr_path(dist_dir).is_file()
        else None,
    }
    mobile = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    if not mobile.is_file():
        raise ProvenanceError(f"missing mobile wasmManifest: {mobile}")
    doc = json.loads(mobile.read_text(encoding="utf-8"))
    doc["frontend_entry_bundle"] = fpr["entry_bundle"]
    doc["frontend_entry_bundle_sha256"] = fpr["entry_bundle_sha256"]
    if fpr.get("dist_tree_sha256"):
        doc["frontend_dist_tree_sha256"] = fpr["dist_tree_sha256"]
    mobile.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    manifest_path = dist_dir / "assets" / "wasmManifest.json"
    if manifest_path.is_file():
        export_doc = json.loads(manifest_path.read_text(encoding="utf-8"))
        export_doc["frontend_entry_bundle"] = fpr["entry_bundle"]
        export_doc["frontend_entry_bundle_sha256"] = fpr["entry_bundle_sha256"]
        manifest_path.write_text(
            json.dumps(export_doc, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    return mobile


def finalize_mobile_wasm_manifest_from_fpr(dist_dir: Path) -> Path:
    """Post-FPR: attach dist tree hash to mobile manifest only (must not mutate frontend/dist)."""
    import json

    from release.constants import ROOT

    fpr = read_fpr(dist_dir=dist_dir)
    mobile = ROOT / "AstroApp" / "assets" / "wasmManifest.json"
    doc = json.loads(mobile.read_text(encoding="utf-8"))
    doc["frontend_dist_tree_sha256"] = fpr["dist_tree_sha256"]
    mobile.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return mobile
