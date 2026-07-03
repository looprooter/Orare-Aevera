#!/usr/bin/env python3
"""
Phase CLEAN-15 — repository artifact forensics and ownership audit.

Read-only investigation. Does not delete or modify production logic.
"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from buildlib.dist_layout import CI_CURRENT

CI_DIR = CI_CURRENT

DISPOSITIONS = ("KEEP", "REGENERATE", "ARCHIVE", "DELETE", "UNKNOWN")

# Directories historically written by build / V1 / tooling
WRITABLE_ROOTS: tuple[str, ...] = (
    "frontend/dist",
    "dist",
    "AstroApp/assets",
    "AstroApp/src/assets",
    "tauri/src-tauri/target",
    "wasm/target",
    "embedded_python",
    "packaging/windows",
    "contract",
    "_archive",
    "logs",
    ".pytest_cache",
    "AstroApp/.expo",
)

SKIP_DIR_PARTS = frozenset({".git", "node_modules", ".venv", "__pycache__"})

V1_VOCABULARY = (
    "certified",
    "certification",
    "provenance",
    "runtime_identity",
    "runtime identity",
    "FPR",
    "frontend-provenance",
    "seal",
    "sealed",
    "gate",
    "manifest",
    "embed",
    "rebake",
    "sync",
    "staging",
    "parity",
    "installer",
    "TER",
    "rebake",
    "orae-frontend-provenance",
    "install_manifest",
)

# Regeneration authority: one command per canonical output
REGENERATION_MAP: dict[str, str] = {
    "dist/artifacts/wasm/engine.wasm": "python scripts/build/build_wasm_engine.py",
    "AstroApp/assets/wasm/engine.wasm": "python scripts/build/stage_mobile_wasm.py",
    "AstroApp/assets/wasmManifest.json": "python scripts/build/stage_mobile_wasm.py",
    "dist/artifacts/frontend": "python scripts/build/build_static_frontend.py --runtime-mode release",
    "dist/artifacts/desktop": "python scripts/build/build_tauri_release.py",
    "wasm/target": "python scripts/build_wasm_engine.py (cargo)",
    "tauri/src-tauri/target": "python scripts/build_tauri_release.py (cargo)",
}

V1_ARTIFACT_PATTERNS = (
    ".orae-frontend-provenance.json",
    "install_manifest.json",
    "runtime_identity.json",
    ".orae-tauri-embed-stamp.json",
    "frontend_provenance.json",
    "tauri_embed_stamp.json",
    "OraeAevara_Setup.exe",
    "OraeAevara_staging",
)

ACTIVE_BUILD_SCRIPTS = (
    "scripts/build/build_wasm_engine.py",
    "scripts/build/stage_mobile_wasm.py",
    "scripts/build/build_static_frontend.py",
    "scripts/build/build_tauri_release.py",
    "scripts/build/tauri_bundle.py",
    "scripts/build/build_project.py",
)

RELEASE_MODULE_META: dict[str, dict[str, str]] = {
    "v1_retired.py": {"kind": "TOOLING", "v1": "no", "survives_v2": "yes", "note": "Retirement guard"},
    "wasm_copy.py": {"kind": "TOOLING", "v1": "no", "survives_v2": "yes", "note": "Canonical WASM copy from freeze lock"},
    "hash_utils.py": {"kind": "TOOLING", "v1": "no", "survives_v2": "yes", "note": "SHA256 helpers"},
    "constants.py": {"kind": "SOURCE", "v1": "no", "survives_v2": "yes", "note": "Version constants"},
    "artifact_scan.py": {"kind": "TOOLING", "v1": "no", "survives_v2": "yes", "note": "Frontend purity scan"},
    "frontend_export_lock.py": {"kind": "TOOLING", "v1": "no", "survives_v2": "maybe", "note": "Export directory lock"},
    "canonical_install.py": {"kind": "SOURCE", "v1": "partial", "survives_v2": "maybe", "note": "Runtime install root constants; TS reads"},
    "aevara_state.py": {"kind": "TOOLING", "v1": "partial", "survives_v2": "review", "note": "Temporal state builder"},
    "manifest_builder.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "dist/release_manifest.json writer"},
    "manifest_verify.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "V1 embed verification"},
    "artifact_signer.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Release signing"},
    "installer_config.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Installer path config"},
    "release_tree.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Release tree layout"},
    "certification.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "CI certification"},
    "certification_report.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Cert reports"},
    "artifact_contract.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Publication bundle contract"},
    "gate_stages.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "CI gate stages"},
    "offline_seal.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Offline seal verify"},
    "reproducibility_lock.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "review", "note": "Engine version lock"},
    "reproducibility_verify.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "Reproducibility checks"},
    "wasmtime_guard.py": {"kind": "TOOLING", "v1": "yes", "survives_v2": "no", "note": "wasmtime CI guard"},
    "frontend_provenance.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "runtime_identity.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "install_manifest.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub; TS still reads JSON artifact"},
    "installer_assets.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "installer_seal.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "frontend_bake_sync.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "build_provenance_gate.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "embedded_frontend_cert.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
    "frontend_bundle_hygiene.py": {"kind": "V1_STUB", "v1": "yes", "survives_v2": "no", "note": "Retired stub"},
}


@dataclass
class ArtifactRecord:
    relative_path: str
    absolute_path: str
    size_bytes: int
    last_modified: str
    writable_root: str
    created_by: str
    written_by: list[str] = field(default_factory=list)
    read_by: list[str] = field(default_factory=list)
    disposition: str = "UNKNOWN"
    regenerable: bool | None = None
    regenerate_command: str | None = None
    v1_only: bool = False
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "relative_path": self.relative_path,
            "absolute_path": self.absolute_path,
            "size_bytes": self.size_bytes,
            "last_modified": self.last_modified,
            "writable_root": self.writable_root,
            "created_by": self.created_by,
            "written_by": self.written_by,
            "read_by": self.read_by,
            "disposition": self.disposition,
            "regenerable": self.regenerable,
            "regenerate_command": self.regenerate_command,
            "v1_only": self.v1_only,
            "notes": self.notes,
        }


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _iter_files_under(rel_root: str) -> list[Path]:
    base = ROOT / rel_root.replace("/", "\\")
    if not base.exists():
        return []
    if base.is_file():
        return [base]
    files: list[Path] = []
    for path in base.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_PARTS for part in path.parts):
            continue
        files.append(path)
    return files


def _writable_root_for(rel: str) -> str:
    for root in sorted(WRITABLE_ROOTS, key=len, reverse=True):
        if rel == root or rel.startswith(root + "/"):
            return root
    return "other"


_REFERENCE_INDEX: dict[str, list[str]] | None = None


def _build_reference_index() -> dict[str, list[str]]:
    """Map filename/path tokens -> files that reference them."""
    index: dict[str, list[str]] = defaultdict(list)
    scan_bases = [
        ROOT / "scripts",
        ROOT / "release",
        ROOT / "AstroApp" / "src",
        ROOT / "tests",
        ROOT / "tauri" / "src-tauri" / "src",
    ]
    for base in scan_bases:
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if not path.is_file() or path.suffix not in {".py", ".ts", ".tsx", ".rs"}:
                continue
            if any(p in SKIP_DIR_PARTS for p in path.parts):
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            rel = _rel(path)
            for token in set(re.findall(r"[\w./-]+\.(?:json|wasm|py|ts|tsx|html|js|exe)", text)):
                if len(token) > 4:
                    index[token].append(rel)
            for term in V1_VOCABULARY:
                if term.lower() in text.lower():
                    index[f"vocab:{term.lower()}"].append(rel)
    return dict(index)


def _reference_index() -> dict[str, list[str]]:
    global _REFERENCE_INDEX
    if _REFERENCE_INDEX is None:
        _REFERENCE_INDEX = _build_reference_index()
    return _REFERENCE_INDEX


def _grep_references(token: str, *, max_hits: int = 12) -> list[str]:
    idx = _reference_index()
    hits = idx.get(token, [])
    if not hits and "/" in token:
        hits = idx.get(Path(token).name, [])
    return sorted(set(hits))[:max_hits]


def _infer_creator(rel: str, name: str) -> str:
    if any(p in name for p in V1_ARTIFACT_PATTERNS):
        return "_archive/installer_pipeline_v1/ (V1 writers retired)"
    if rel.startswith("frontend/dist/"):
        if name in (".orae-frontend-provenance.json", "runtime_identity.json", "install_manifest.json"):
            return "V1: release/frontend_bake_sync + install_manifest (retired)"
        return "scripts/build_static_frontend.py (Expo export + wasm_copy)"
    if rel.startswith("dist/wasm/"):
        return "scripts/build_wasm_engine.py"
    if rel.startswith("AstroApp/assets/wasm"):
        return "scripts/stage_mobile_wasm.py"
    if rel.startswith("dist/desktop-tauri/"):
        return "scripts/build_tauri_release.py (tauri_bundle)"
    if rel.startswith("dist/windows/"):
        return "V1: scripts/build_windows_installer.py (retired)"
    if rel.startswith("dist/OraeAevara_staging"):
        return "V1: scripts/build_windows_installer.py (retired)"
    if rel.startswith("dist/ci/"):
        return "scripts/run_phase_clean_* / audit scripts"
    if rel.startswith("dist/release/"):
        return "scripts/stage_release_tree.py (legacy orchestrator)"
    if rel.startswith("wasm/target") or rel.startswith("tauri/src-tauri/target"):
        return "cargo build (cache)"
    if rel.startswith("_archive/"):
        return "CLEAN-11/12/13/14 archival scripts"
    if rel.startswith("contract/"):
        return "scripts/contract_integrity.py / generate_aevara_state.py (source-controlled locks)"
    return "unknown"


def _classify_artifact(rel: str, name: str) -> tuple[str, bool | None, str | None, bool, str]:
    """Return disposition, regenerable, command, v1_only, notes."""
    v1_only = any(p in rel or p in name for p in V1_ARTIFACT_PATTERNS)

    if rel.startswith("_archive/"):
        return "ARCHIVE", False, None, True, "Historical archive"

    if rel.startswith("dist/ci/"):
        return "KEEP", True, "python scripts/run_phase_clean_15.py", False, "Audit reports"

    if name in (".orae-frontend-provenance.json", "runtime_identity.json", "install_manifest.json"):
        return (
            "DELETE",
            True,
            "python scripts/build_static_frontend.py (V1 sidecars no longer written)",
            True,
            "V1 sidecar; active build no longer writes; stale on disk",
        )

    if rel.startswith("dist/windows/") or rel.startswith("dist/OraeAevara_staging"):
        return "ARCHIVE", False, None, True, "V1 installer output; regenerate only via archived V1"

    if rel in REGENERATION_MAP or any(rel.startswith(k + "/") for k in REGENERATION_MAP):
        for prefix, cmd in REGENERATION_MAP.items():
            if rel == prefix or rel.startswith(prefix + "/"):
                if v1_only:
                    return "ARCHIVE", True, cmd, True, "Under regenerable tree but contains V1 artifacts"
                return "REGENERATE", True, cmd, False, "Canonical build output"
        return "REGENERATE", True, REGENERATION_MAP.get("frontend/dist"), False, ""

    if rel.startswith("wasm/target") or rel.startswith("tauri/src-tauri/target"):
        return "DELETE", True, "cargo build", False, "Build cache — safe to delete"

    if rel.startswith("dist/android") or rel.startswith("dist/ios") or rel.startswith("dist/linux"):
        return "ARCHIVE", False, None, True, "Legacy platform release outputs"

    if rel.startswith("dist/distribution") or rel.startswith("dist/installer"):
        return "ARCHIVE", False, None, True, "Legacy distribution manifests"

    if rel == "dist/release_manifest.json":
        return "REGENERATE", True, "release/manifest_builder.py (legacy)", True, "V1-era release manifest"

    if rel.startswith("buildlib/") and rel.endswith(".py"):
        return "KEEP", False, None, False, "buildlib/ is source/tooling not generated"
    if rel.startswith("release/") and rel.endswith(".py"):
        return "KEEP", False, None, False, "release/ is compatibility shim only"

    if rel.startswith("contract/"):
        return "KEEP", False, None, False, "Source-controlled contract locks"

    return "UNKNOWN", None, None, v1_only, ""


def build_writable_directory_report() -> dict[str, Any]:
    directories: list[dict[str, Any]] = []
    for root in WRITABLE_ROOTS:
        base = ROOT / root.replace("/", "\\")
        exists = base.exists()
        file_count = 0
        total_bytes = 0
        if exists and base.is_dir():
            for f in _iter_files_under(root):
                file_count += 1
                total_bytes += f.stat().st_size
        elif exists and base.is_file():
            file_count = 1
            total_bytes = base.stat().st_size
        directories.append(
            {
                "path": root,
                "exists": exists,
                "file_count": file_count,
                "total_bytes": total_bytes,
                "regenerate_command": REGENERATION_MAP.get(root),
                "notes": _writable_root_notes(root),
            }
        )
    return {
        "schema": "orae-writable-directory-report/v1",
        "timestamp": _now(),
        "directories": directories,
    }


def _writable_root_notes(root: str) -> str:
    notes = {
        "frontend/dist": "Expo static export; may contain stale V1 sidecars until next clean export",
        "dist": "All build outputs; gitignored; mix of canonical + V1 + legacy platform",
        "AstroApp/assets": "Mobile WASM staging from stage_mobile_wasm.py",
        "release": "Python SOURCE/TOOLING library — not a generated artifact directory",
        "contract": "Source-controlled locks and certificates",
        "_archive": "Forensic archives from CLEAN phases",
    }
    return notes.get(root, "")


def build_artifact_ownership_report(*, max_files: int = 3000) -> dict[str, Any]:
    _reference_index()  # warm cache once
    records: list[ArtifactRecord] = []
    seen: set[str] = set()

    for root in WRITABLE_ROOTS:
        if root == "release":  # source code, not generated artifacts
            continue
        for path in _iter_files_under(root):
            rel = _rel(path)
            if rel in seen:
                continue
            seen.add(rel)
            if len(records) >= max_files:
                break
            stat = path.stat()
            name = path.name
            disposition, regenerable, cmd, v1_only, notes = _classify_artifact(rel, name)
            token = name if name.startswith(".") else path.name
            readers = _grep_references(name, max_hits=8)
            if rel.startswith("frontend/dist") and name.endswith(".js"):
                readers.extend(_grep_references("entry-", max_hits=3)[:2])

            records.append(
                ArtifactRecord(
                    relative_path=rel,
                    absolute_path=str(path.resolve()),
                    size_bytes=stat.st_size,
                    last_modified=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                    .replace(microsecond=0)
                    .isoformat(),
                    writable_root=_writable_root_for(rel),
                    created_by=_infer_creator(rel, name),
                    written_by=_grep_writers(rel, name),
                    read_by=sorted(set(readers))[:10],
                    disposition=disposition,
                    regenerable=regenerable,
                    regenerate_command=cmd,
                    v1_only=v1_only,
                    notes=notes,
                )
            )

    by_disposition: dict[str, int] = defaultdict(int)
    for r in records:
        by_disposition[r.disposition] += 1

    # Highlight key forensic examples
    examples = [
        r.to_dict()
        for r in records
        if r.relative_path.endswith(
            (
                "install_manifest.json",
                ".orae-frontend-provenance.json",
                "runtime_identity.json",
                "engine.wasm",
            )
        )
    ][:20]

    return {
        "schema": "orae-artifact-ownership-report/v1",
        "timestamp": _now(),
        "artifact_count": len(records),
        "by_disposition": dict(by_disposition),
        "forensic_examples": examples,
        "artifacts": [r.to_dict() for r in sorted(records, key=lambda x: x.relative_path)],
    }


def _grep_writers(rel: str, name: str) -> list[str]:
    writers: list[str] = []
    patterns = [name, rel.replace("\\", "/")]
    if "frontend/dist" in rel:
        patterns.append("build_static_frontend")
    if "desktop-tauri" in rel:
        patterns.append("tauri_bundle")
    if "wasm" in name:
        patterns.extend(["build_wasm_engine", "wasm_copy", "stage_mobile_wasm"])
    for pat in patterns:
        for hit in _grep_references(pat, max_hits=5):
            if hit not in writers:
                writers.append(hit)
    return writers[:10]


def build_vocabulary_audit() -> dict[str, Any]:
    idx = _reference_index()
    occurrences: list[dict[str, Any]] = []
    for term in V1_VOCABULARY:
        hits_raw = idx.get(f"vocab:{term.lower()}", [])
        term_hits = []
        for rel in sorted(set(hits_raw))[:20]:
            classification = _classify_vocabulary_hit(rel, term)
            term_hits.append(
                {
                    "path": rel,
                    "classification": classification,
                    "reason": _vocab_reason(rel, term),
                }
            )
        occurrences.append({"term": term, "hit_count": len(hits_raw), "hits": term_hits})

    return {
        "schema": "orae-vocabulary-audit/v1",
        "timestamp": _now(),
        "terms_scanned": len(V1_VOCABULARY),
        "occurrences": occurrences,
        "bleeding_risk": [
            "buildlib/wasm_copy.py uses legacy wording in comments only",
            "frontend/dist/ still contains V1 sidecars from last pre-CLEAN-14 build",
            "AstroApp/src/runtime/* still reads install_manifest.json at runtime",
            "build_release_all.py name implies packaging though it is now build-only",
        ],
    }


def _classify_vocabulary_hit(rel: str, term: str) -> str:
    if rel.startswith("_archive/"):
        return "ARCHIVE"
    if "V1_STUB" in RELEASE_MODULE_META.get(Path(rel).name, {}).get("kind", ""):
        return "DELETE"
    if rel.endswith(".py") and Path(rel).name in RELEASE_MODULE_META:
        meta = RELEASE_MODULE_META[Path(rel).name]
        if meta.get("v1") == "yes" and meta.get("kind") == "V1_STUB":
            return "DELETE"
        if meta.get("v1") == "yes":
            return "ARCHIVE"
    if rel.startswith("AstroApp/src/"):
        if term in ("install_manifest", "runtime_identity", "provenance", "manifest"):
            return "KEEP"
        return "UNKNOWN"
    if rel.startswith("frontend/dist/"):
        if term in ("provenance", "manifest", "runtime_identity", "FPR", "certified"):
            return "DELETE"
    if rel == "buildlib/wasm_copy.py" and term == "certified":
        return "UNKNOWN"
    return "UNKNOWN"


def _vocab_reason(rel: str, term: str) -> str:
    if rel.startswith("AstroApp/src/runtime"):
        return "Runtime reader — TS unchanged; writers retired in CLEAN-14"
    if rel.startswith("_archive/"):
        return "Historical V1 reference"
    if rel.startswith("frontend/dist"):
        return "Stale V1 artifact on disk; active build no longer writes"
    if rel == "buildlib/wasm_copy.py":
        return "Active minimal build helper; rename recommended for V2"
    return ""


def build_release_folder_audit() -> dict[str, Any]:
    modules: list[dict[str, Any]] = []
    release_dir = ROOT / "release"
    for path in sorted(release_dir.glob("*.py")):
        name = path.name
        meta = RELEASE_MODULE_META.get(name, {})
        kind = meta.get("kind", "UNKNOWN")
        if path.stat().st_size < 400 and "RETIRED" in path.read_text(encoding="utf-8", errors="replace"):
            kind = "V1_STUB"
        imports_from = _grep_references(f"release.{name[:-3]}", max_hits=8)
        modules.append(
            {
                "module": f"buildlib/{name}",
                "kind": kind,
                "v1": meta.get("v1", "unknown"),
                "survives_v2": meta.get("survives_v2", "unknown"),
                "note": meta.get("note", ""),
                "imported_by": imports_from,
                "lines": sum(1 for _ in path.open(encoding="utf-8", errors="replace")),
            }
        )

    by_kind: dict[str, int] = defaultdict(int)
    for m in modules:
        by_kind[m["kind"]] += 1

    return {
        "schema": "orae-release-folder-audit/v1",
        "timestamp": _now(),
        "verdict": (
            "buildlib/ is active production tooling (7 modules). "
            "release/ is shim-only. Legacy modules in _archive/installer_pipeline_v1/release/clean_17_legacy/. "
            "It is SOURCE (Python library), not GENERATED. "
            "~40% of modules are V1 stubs; ~35% are legacy CI/certification; "
            "~25% are active minimal-build helpers."
        ),
        "by_kind": dict(by_kind),
        "modules": modules,
        "v2_survivors_recommended": [
            "buildlib/hash_utils.py",
            "buildlib/constants.py",
            "buildlib/artifact_scan.py",
            "buildlib/v1_retired.py",
            "buildlib/wasm_copy.py",
        ],
        "v2_candidates_for_removal": [
            m["module"]
            for m in modules
            if m.get("v1") == "yes" or m.get("kind") in ("V1_STUB",)
        ],
    }


def build_dist_audit() -> dict[str, Any]:
    dist = ROOT / "dist"
    entries: list[dict[str, Any]] = []
    if not dist.is_dir():
        return {"schema": "orae-dist-audit/v1", "timestamp": _now(), "entries": []}

    for child in sorted(dist.iterdir()):
        rel = _rel(child)
        if child.is_file():
            disp, reg, cmd, v1, notes = _classify_artifact(rel, child.name)
            entries.append(
                {
                    "path": rel,
                    "type": "file",
                    "generates": _infer_creator(rel, child.name),
                    "regenerate_command": cmd,
                    "canonical": rel.startswith("dist/wasm"),
                    "disposition": disp,
                    "v1_only": v1,
                    "notes": notes,
                }
            )
            continue
        file_count = sum(1 for _ in child.rglob("*") if _.is_file())
        rel_dir = rel
        disp, reg, cmd, v1, notes = _classify_artifact(rel_dir, child.name)
        entries.append(
            {
                "path": rel_dir,
                "type": "directory",
                "file_count": file_count,
                "generates": _infer_creator(rel_dir, child.name),
                "regenerate_command": REGENERATION_MAP.get(rel_dir.replace("dist/", ""), cmd),
                "canonical": rel_dir in {
                    "dist/wasm",
                    "dist/desktop-tauri",
                    "dist/ci",
                },
                "temporary": rel_dir.startswith("dist/") and "staging" in rel_dir.lower(),
                "historical": v1 or rel_dir.startswith("dist/OraeAevara"),
                "safe_to_archive": disp == "ARCHIVE",
                "safe_to_delete": disp == "DELETE",
                "disposition": disp,
                "notes": notes,
            }
        )

    non_regenerable = [e for e in entries if not e.get("regenerate_command") and e["path"] != "dist/ci"]

    return {
        "schema": "orae-dist-audit/v1",
        "timestamp": _now(),
        "principle": "Every dist/ child must map to exactly one regeneration command or be ARCHIVE/DELETE",
        "entries": entries,
        "violations": non_regenerable,
        "duplicate_outputs": [
            {
                "artifact": "frontend export",
                "locations": ["frontend/dist", "dist/desktop-tauri/frontend/dist", "dist/OraeAevara_staging/frontend/dist"],
                "canonical": "frontend/dist",
            },
            {
                "artifact": "engine.wasm",
                "locations": [
                    "dist/wasm/engine.wasm",
                    "AstroApp/assets/wasm/engine.wasm",
                    "frontend/dist/assets/wasm/engine.wasm",
                    "dist/desktop-tauri/assets/engine.wasm",
                ],
                "canonical": "dist/wasm/engine.wasm",
            },
        ],
    }


def build_artifact_dependency_graph() -> dict[str, Any]:
    nodes = [
        {"id": "wasm/source", "kind": "source", "path": "wasm/src/"},
        {"id": "dist/artifacts/wasm/engine.wasm", "kind": "artifact", "path": "dist/artifacts/wasm/engine.wasm"},
        {"id": "AstroApp/assets/wasm", "kind": "artifact", "path": "AstroApp/assets/wasm/"},
        {"id": "dist/artifacts/frontend", "kind": "artifact", "path": "dist/artifacts/frontend/"},
        {"id": "dist/artifacts/desktop", "kind": "artifact", "path": "dist/artifacts/desktop/"},
        {"id": "dist/windows", "kind": "artifact", "path": "dist/windows/", "status": "V1_retired"},
        {"id": "runtime/webview", "kind": "consumer", "path": "AstroApp Tauri WebView"},
    ]
    edges = [
        {"from": "wasm/source", "to": "dist/artifacts/wasm/engine.wasm", "via": "build_wasm_engine.py"},
        {"from": "dist/artifacts/wasm/engine.wasm", "to": "AstroApp/assets/wasm", "via": "stage_mobile_wasm.py"},
        {"from": "dist/artifacts/wasm/engine.wasm", "to": "dist/artifacts/frontend", "via": "build_static_frontend.py + wasm_copy"},
        {"from": "AstroApp/src", "to": "dist/artifacts/frontend", "via": "build_static_frontend.py (Expo export)"},
        {"from": "dist/artifacts/frontend", "to": "dist/artifacts/desktop", "via": "build_tauri_release.py"},
        {"from": "dist/artifacts/desktop", "to": "runtime/webview", "via": "Tauri embed"},
        {"from": "dist/artifacts/frontend", "to": "runtime/webview", "via": "compat frontend/dist junction (dev/Tauri config)"},
    ]
    orphans = [
        "frontend/dist — junction view to dist/artifacts/frontend",
        "dist/wasm — junction view to dist/artifacts/wasm",
        "dist/desktop-tauri — junction view to dist/artifacts/desktop",
        "dist/OraeAevara_staging — V1 staging, archived",
        "dist/windows/OraeAevara_Setup.exe — V1 installer, no active writer",
    ]
    multi_writer = [
        "engine.wasm — build_wasm_engine (create), wasm_copy (mirror), stage_mobile_wasm (copy)",
    ]
    no_reader = [
        "dist/ci/* reports — forensic only",
        "dist/release/_test_* — archived tests",
    ]
    return {
        "schema": "orae-artifact-dependency-graph/v1",
        "timestamp": _now(),
        "nodes": nodes,
        "edges": edges,
        "orphan_artifacts": orphans,
        "multiple_writers": multi_writer,
        "no_readers": no_reader,
    }


def build_redundancy_report() -> dict[str, Any]:
    return {
        "schema": "orae-redundancy-report/v1",
        "timestamp": _now(),
        "findings": [
            {
                "id": "wasm_sync_certified_vocab",
                "severity": "medium",
                "summary": "buildlib/ collapsed to 7 active modules (CLEAN-17)",
                "recommendation": "Use buildlib/ in new code; release/ shims for tests only",
            },
            {
                "id": "frontend_dist_v1_sidecars",
                "severity": "high",
                "summary": "frontend/dist still has FPR, install_manifest, runtime_identity from last V1 build",
                "recommendation": "DELETE on next clean export or explicit CLEAN-15 cleanup pass",
            },
            {
                "id": "release_folder_bloat",
                "severity": "high",
                "summary": "Legacy release modules archived to clean_17_legacy",
                "recommendation": "Remove stubs; move legacy CI imports to _archive or retire ci_release_gate",
            },
            {
                "id": "dist_duplicate_trees",
                "severity": "high",
                "summary": "dist/desktop-tauri, dist/OraeAevara_staging, dist/windows duplicate frontend/wasm",
                "recommendation": "Archive staging/windows; single canonical: frontend/dist + dist/desktop-tauri",
            },
            {
                "id": "build_release_all_name",
                "severity": "low",
                "summary": "'release' in build_release_all.py implies packaging",
                "recommendation": "Rename to build_project.py in V2 prep",
            },
            {
                "id": "wasm_mirrors",
                "severity": "medium",
                "summary": "4+ engine.wasm copies across repo",
                "recommendation": "V2: one canonical wasm + explicit copy step in pipeline graph",
            },
            {
                "id": "scripts_import_v1_stubs",
                "severity": "medium",
                "summary": "ci_release_gate, build_linux_release, verify_embedded_frontend still import retired modules",
                "recommendation": "Retire or archive those scripts; they are not in minimal chain",
            },
        ],
        "estimated_removable_fraction": "Historical dist/ trees archived; buildlib/ at minimum",
    }


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def run_all_audits() -> dict[str, Path]:
    CI_DIR.mkdir(parents=True, exist_ok=True)
    outputs = {
        "writable_directory_report": CI_DIR / "writable_directory_report.json",
        "artifact_ownership_report": CI_DIR / "artifact_ownership_report.json",
        "vocabulary_audit": CI_DIR / "vocabulary_audit.json",
        "release_folder_audit": CI_DIR / "release_folder_audit.json",
        "dist_audit": CI_DIR / "dist_audit.json",
        "artifact_dependency_graph": CI_DIR / "artifact_dependency_graph.json",
        "redundancy_report": CI_DIR / "redundancy_report.json",
        "cleanup_report": CI_DIR / "cleanup_report.json",
    }
    reports = {
        "writable_directory_report": build_writable_directory_report(),
        "artifact_ownership_report": build_artifact_ownership_report(),
        "vocabulary_audit": build_vocabulary_audit(),
        "release_folder_audit": build_release_folder_audit(),
        "dist_audit": build_dist_audit(),
        "artifact_dependency_graph": build_artifact_dependency_graph(),
        "redundancy_report": build_redundancy_report(),
    }
    for key, doc in reports.items():
        outputs[key].write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    summary = {
        "schema": "orae-clean-15-cleanup-report/v1",
        "timestamp": _now(),
        "phase": "CLEAN-15",
        "reports": {k: _rel(v) for k, v in outputs.items()},
        "headline_findings": reports["redundancy_report"]["findings"][:5],
        "artifact_dispositions": reports["artifact_ownership_report"]["by_disposition"],
        "release_verdict": reports["release_folder_audit"]["verdict"],
        "no_deletions_performed": True,
    }
    outputs["cleanup_report"].write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return outputs


def main() -> int:
    paths = run_all_audits()
    for name, path in paths.items():
        print(f"{name} -> {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
