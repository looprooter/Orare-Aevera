#!/usr/bin/env python3
"""
Phase CLEAN-13 — repository inventory, classification, dependency graph, duplicate detection.

Read-only analysis. Does not modify production source (CALENDAR, COSMOLOGY, AstroApp logic, etc.).
"""

from __future__ import annotations

import ast
import json
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]

INVENTORY_EXTENSIONS = frozenset(
    {
        ".py",
        ".ts",
        ".tsx",
        ".json",
        ".toml",
        ".wasm",
        ".exe",
        ".dll",
        ".iss",
        ".md",
        ".rs",
        ".bat",
        ".sh",
    }
)

SKIP_DIR_NAMES = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "__pycache__",
    }
)

CACHE_DIR_NAMES = frozenset(
    {
        "__pycache__",
        ".pytest_cache",
        ".expo",
        ".metro",
        "target",
        "_proc_macro2_isolate",
    }
)

PROTECTED_PREFIXES = (
    "CALENDAR/",
    "CALENDAR\\",
    "COSMOLOGY/",
    "COSMOLOGY\\",
)

PRODUCTION_SOURCE_PREFIXES = (
    "AstroApp/src/",
    "AstroApp/src\\",
    "engine/",
    "engine\\",
    "wasm/src/",
    "wasm/src\\",
    "tauri/src-tauri/src/",
    "tauri/src-tauri/src\\",
    "api/",
    "api\\",
    "CALENDAR/",
    "CALENDAR\\",
    "COSMOLOGY/",
    "COSMOLOGY\\",
    "CALENDAR_UI_GRID_ADAPTER/",
    "CALENDAR_UI_GRID_ADAPTER\\",
)

BUILD_INPUT_PREFIXES = (
    "scripts/",
    "scripts\\",
    "release/",
    "release\\",
    "packaging/",
    "packaging\\",
    "contract/",
    "contract\\",
    "tests/",
    "tests\\",
    "AstroApp/package.json",
    "AstroApp/app.json",
    "pyproject.toml",
    "wasm/Cargo.toml",
    "tauri/src-tauri/Cargo.toml",
)

GENERATED_PREFIXES = (
    "dist/artifacts/frontend/",
    "dist/artifacts/frontend\\",
    "frontend/dist/",
    "frontend/dist\\",
    "dist/",
    "dist\\",
    "wasm/target/",
    "wasm/target\\",
    "tauri/src-tauri/target/",
    "tauri/src-tauri/target\\",
    "embedded_python/",
    "embedded_python\\",
    "AstroApp/assets/wasm/",
    "AstroApp/assets/wasm\\",
)

HISTORICAL_PREFIXES = (
    "legacy/",
    "legacy\\",
    "_archive/",
    "_archive\\",
    "docs/archive/",
    "docs/archive\\",
    "CALENDAR/_archive/",
    "CALENDAR/_archive\\",
)

ACTIVE_ARTIFACT_PATHS = (
    "dist/artifacts/frontend",
    "dist/artifacts/wasm/engine.wasm",
    "dist/artifacts/desktop",
    "dist/ci/current",
)

DUPLICATE_SYSTEM_DEFS: list[dict[str, Any]] = [
    {
        "id": "installer_generators",
        "description": "Windows/desktop installer assembly entrypoints",
        "members": [
            "scripts/build_windows_installer.py",
            "scripts/build_orae_aevara_package.py",
            "scripts/build_orae_aevara_exe.py",
            "scripts/tauri_bundle.py",
            "scripts/build_installer_manifests.py",
        ],
        "canonical": "scripts/build_windows_installer.py",
        "status": "overlapping — V1 preserved; V2 not started",
    },
    {
        "id": "manifest_writers",
        "description": "Release/install manifest writers",
        "members": [
            "release/manifest_builder.py",
            "release/install_manifest.py",
            "scripts/build_installer_manifests.py",
            "scripts/distribution_lib.py",
            "scripts/build_aevaran_distribution.py",
        ],
        "canonical": "release/install_manifest.py (runtime) + release/manifest_builder.py (dist/release_manifest.json)",
        "status": "distinct scopes — document boundaries",
    },
    {
        "id": "provenance_writers",
        "description": "Frontend provenance and identity certification",
        "members": [
            "release/frontend_provenance.py",
            "release/runtime_identity.py",
            "release/frontend_bake_sync.py",
            "release/build_provenance_gate.py",
            "release/embedded_frontend_cert.py",
        ],
        "canonical": "release/frontend_provenance.py (FPR) + release/runtime_identity.py",
        "status": "active V1 chain — do not collapse during CLEAN-13",
    },
    {
        "id": "wasm_copy_paths",
        "description": "Certified engine.wasm propagation mirrors",
        "members": [
            "dist/artifacts/wasm/engine.wasm",
            "AstroApp/assets/wasm/engine.wasm",
            "dist/artifacts/frontend/assets/wasm/engine.wasm",
            "dist/OraeAevara_staging/wasm/engine.wasm",
            "dist/OraeAevara_staging/frontend/dist/assets/wasm/engine.wasm",
            "release/installer_assets.py::copy_certified_wasm",
            "scripts/build/stage_mobile_wasm.py",
            "scripts/build/build_static_frontend.py::_stage_wasm_in_export",
        ],
        "canonical": "dist/artifacts/wasm/engine.wasm",
        "status": "intentional mirrors — single certified source",
    },
    {
        "id": "staging_roots",
        "description": "Desktop/install staging directory trees",
        "members": [
            "dist/OraeAevara_staging",
            "dist/artifacts/desktop",
            "dist/OraeAevara_v1.0.1",
            "dist/release/v1.0.1",
        ],
        "canonical": "dist/OraeAevara_staging (Windows installer staging)",
        "status": "parallel trees — archive historical copies",
    },
    {
        "id": "frontend_export_roots",
        "description": "Static frontend export locations",
        "members": [
            "dist/artifacts/frontend",
            "dist/artifacts/desktop/frontend/dist",
        ],
        "canonical": "dist/artifacts/frontend",
        "status": "workspace export + staged copies",
    },
]

ARCHIVE_CANDIDATES = (
    "dist/OraeAevara_v1.0.1",
    "dist/release/_test_assemble",
    "dist/release/_test_contract",
    "dist/release/_test_forbidden",
    "dist/_proc_macro2_isolate",
)

CACHE_DELETE_CANDIDATES = (
    "__pycache__",
    ".pytest_cache",
    "dist/_proc_macro2_isolate",
)

SCRIPT_INVOCATION_RE = re.compile(
    r"(?:subprocess\.(?:run|Popen)|os\.system|_run\()\s*\(\s*\[.*?['\"]([^'\"]+\.py)['\"]",
    re.DOTALL,
)


@dataclass
class InventoryItem:
    absolute_path: str
    relative_path: str
    category: str
    generated_or_source: str
    referenced_by_production: bool
    referenced_by_tests: bool
    referenced_by_tooling: bool
    last_modified: str
    size_bytes: int
    recommended_disposition: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "absolute_path": self.absolute_path,
            "relative_path": self.relative_path,
            "category": self.category,
            "generated_or_source": self.generated_or_source,
            "referenced_by_production": self.referenced_by_production,
            "referenced_by_tests": self.referenced_by_tests,
            "referenced_by_tooling": self.referenced_by_tooling,
            "last_modified": self.last_modified,
            "size_bytes": self.size_bytes,
            "recommended_disposition": self.recommended_disposition,
        }


@dataclass
class ForensicsReport:
    inventory: list[InventoryItem] = field(default_factory=list)
    duplicate_systems: list[dict[str, Any]] = field(default_factory=list)
    dependency_graph: dict[str, Any] = field(default_factory=dict)
    cache_report: dict[str, Any] = field(default_factory=dict)


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _is_protected(rel: str) -> bool:
    norm = rel.replace("\\", "/")
    return any(norm.startswith(p.replace("\\", "/")) for p in PROTECTED_PREFIXES)


def _is_under_skipped_root(path: Path) -> bool:
    return any(part in {".git", "node_modules", ".venv"} for part in path.parts)


def _should_skip_dir(path: Path) -> bool:
    return _is_under_skipped_root(path) or any(part in SKIP_DIR_NAMES for part in path.parts)


def _classify_path(rel: str) -> tuple[str, str, str]:
    norm = rel.replace("\\", "/")
    if any(norm.startswith(p.replace("\\", "/")) for p in HISTORICAL_PREFIXES):
        return "historical_artifact", "historical", "archive"
    if any(part in CACHE_DIR_NAMES for part in Path(norm).parts):
        return "temporary_build_state", "generated", "delete_cache"
    if norm.endswith("__pycache__") or "/__pycache__/" in f"/{norm}/":
        return "temporary_build_state", "generated", "delete_cache"
    if any(norm.startswith(p.replace("\\", "/")) for p in GENERATED_PREFIXES):
        if norm in {p.replace("\\", "/") for p in ACTIVE_ARTIFACT_PATHS} or any(
            norm.startswith(p.replace("\\", "/") + "/") for p in ACTIVE_ARTIFACT_PATHS
        ):
            return "generated_artifact", "generated", "keep"
        if "dist/release/_test" in norm or norm.startswith("dist/OraeAevara_v1.0.1"):
            return "historical_artifact", "generated", "archive"
        if norm.startswith("dist/ci/"):
            return "generated_artifact", "generated", "keep"
        if norm.startswith("dist/windows/"):
            return "generated_artifact", "generated", "keep"
        if norm.startswith("dist/wasm/"):
            return "generated_artifact", "generated", "keep"
        if norm.startswith("dist/OraeAevara_staging"):
            return "generated_artifact", "generated", "keep"
        return "generated_artifact", "generated", "review"
    if any(norm.startswith(p.replace("\\", "/")) for p in PRODUCTION_SOURCE_PREFIXES):
        return "production_source", "source", "keep"
    if any(norm.startswith(p.replace("\\", "/")) for p in BUILD_INPUT_PREFIXES):
        return "build_input", "source", "keep"
    if norm.startswith("docs/"):
        return "build_input", "source", "keep"
    if norm.startswith("AstroApp/") and not norm.startswith("AstroApp/src/"):
        if norm.startswith("AstroApp/assets/"):
            return "build_input", "source", "keep"
        return "build_input", "source", "keep"
    if norm.startswith("frontend/") and not norm.startswith("frontend/dist/"):
        return "build_input", "source", "keep"
    if norm.startswith("logs/"):
        return "temporary_build_state", "generated", "review"
    return "build_input", "source", "review"


def _iter_inventory_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if path.is_dir():
            continue
        if _should_skip_dir(path):
            continue
        rel = _rel(path)
        if _is_protected(rel) and path.suffix.lower() not in INVENTORY_EXTENSIONS:
            continue
        if path.suffix.lower() in INVENTORY_EXTENSIONS or path.name in (
            "OraeAevara.iss",
            "Cargo.toml",
            "Cargo.lock",
        ):
            files.append(path)
    return files


def _build_reference_index() -> dict[str, dict[str, bool]]:
    """Map relative path -> who references it (production/tests/tooling)."""
    refs: dict[str, dict[str, bool]] = defaultdict(
        lambda: {"production": False, "tests": False, "tooling": False}
    )

    scan_paths: list[Path] = []
    for base in (ROOT / "AstroApp" / "src", ROOT / "engine", ROOT / "release", ROOT / "scripts", ROOT / "tests"):
        if base.is_dir():
            scan_paths.extend(p for p in base.rglob("*") if p.is_file() and p.suffix in {".py", ".ts", ".tsx"})

    import_res: list[tuple[str, str]] = []
    for path in scan_paths:
        rel = _rel(path)
        bucket = "production" if rel.startswith(("AstroApp/src/", "engine/")) else (
            "tests" if rel.startswith("tests/") else "tooling"
        )
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for token in re.findall(r"['\"]([A-Za-z0-9_./\\-]+\.(?:py|ts|tsx|json|wasm|iss))['\"]", text):
            norm = token.replace("\\", "/")
            if norm.startswith("."):
                continue
            refs[norm][bucket] = True
            refs[Path(norm).name][bucket] = True

        if path.suffix == ".py":
            try:
                tree = ast.parse(text)
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.module:
                    refs[node.module.replace(".", "/") + ".py"]["production" if bucket == "production" else bucket] = True

    return refs


def build_inventory(reference_index: dict[str, dict[str, bool]] | None = None) -> list[InventoryItem]:
    reference_index = reference_index or _build_reference_index()
    items: list[InventoryItem] = []

    for path in _iter_inventory_files():
        rel = _rel(path)
        category, gen_src, disposition = _classify_path(rel)
        stat = path.stat()
        ref = reference_index.get(rel, reference_index.get(path.name, {}))
        items.append(
            InventoryItem(
                absolute_path=str(path.resolve()),
                relative_path=rel,
                category=category,
                generated_or_source=gen_src,
                referenced_by_production=bool(ref.get("production")),
                referenced_by_tests=bool(ref.get("tests")),
                referenced_by_tooling=bool(ref.get("tooling")),
                last_modified=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                .replace(microsecond=0)
                .isoformat(),
                size_bytes=stat.st_size,
                recommended_disposition=disposition,
            )
        )

    # Directory-level cache aggregates
    for cache_name in ("node_modules", ".venv", ".expo", ".pytest_cache"):
        for path in ROOT.rglob(cache_name):
            if path.is_dir() and path.name == cache_name:
                if _should_skip_dir(path.parent):
                    continue
                rel = _rel(path)
                stat = path.stat()
                items.append(
                    InventoryItem(
                        absolute_path=str(path.resolve()),
                        relative_path=rel,
                        category="temporary_build_state",
                        generated_or_source="generated",
                        referenced_by_production=False,
                        referenced_by_tests=False,
                        referenced_by_tooling=True,
                        last_modified=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                        .replace(microsecond=0)
                        .isoformat(),
                        size_bytes=0,
                        recommended_disposition="delete_cache" if cache_name != ".venv" else "keep",
                    )
                )

    return sorted(items, key=lambda i: i.relative_path)


def build_duplicate_systems() -> list[dict[str, Any]]:
    systems: list[dict[str, Any]] = []
    for spec in DUPLICATE_SYSTEM_DEFS:
        members: list[dict[str, Any]] = []
        for member in spec["members"]:
            if "::" in member:
                members.append({"path": member, "exists": True, "kind": "symbol"})
                continue
            path = ROOT / member.replace("/", "\\")
            members.append(
                {
                    "path": member,
                    "exists": path.exists(),
                    "kind": "path" if path.suffix else "tree",
                }
            )
        systems.append(
            {
                "id": spec["id"],
                "description": spec["description"],
                "canonical": spec["canonical"],
                "status": spec["status"],
                "members": members,
            }
        )
    return systems


def _extract_python_imports(path: Path) -> list[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return []
    imports: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    return imports


def build_dependency_graph() -> dict[str, Any]:
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, str]] = []

    key_scripts = sorted((ROOT / "scripts").glob("*.py"))
    release_modules = sorted((ROOT / "release").glob("*.py"))

    for path in key_scripts + release_modules:
        rel = _rel(path)
        imports = _extract_python_imports(path)
        nodes[rel] = {
            "kind": "script" if rel.startswith("scripts/") else "release_module",
            "imports": imports,
            "production": rel.startswith("scripts/build_") or rel in {
                "release/install_manifest.py",
                "release/frontend_provenance.py",
                "release/runtime_identity.py",
                "release/installer_assets.py",
            },
            "tests_only": rel.startswith("tests/"),
            "tooling_only": True,
        }
        for imp in imports:
            if imp.startswith("release.") or imp.startswith("scripts."):
                edges.append({"from": rel, "to": imp.replace(".", "/") + ".py", "kind": "import"})

    # Script subprocess invocations
    for path in key_scripts:
        rel = _rel(path)
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for match in re.finditer(r"['\"](scripts/[A-Za-z0-9_./-]+\.py)['\"]", text):
            target = match.group(1)
            edges.append({"from": rel, "to": target, "kind": "subprocess"})

    # V1 installer pipeline chain
    pipeline_chain = [
        "scripts/build_windows_installer.py",
        "scripts/stage_mobile_wasm.py",
        "scripts/build_static_frontend.py",
        "scripts/build_tauri_release.py",
        "scripts/build_orae_aevara_package.py",
        "scripts/build_orae_aevara_exe.py",
        "release/install_manifest.py",
        "release/frontend_provenance.py",
        "release/runtime_identity.py",
        "release/build_provenance_gate.py",
        "packaging/windows/OraeAevara.iss",
    ]
    for i, step in enumerate(pipeline_chain):
        nodes.setdefault(step, {"kind": "pipeline", "production": True, "tooling_only": False})
        if i > 0:
            edges.append({"from": pipeline_chain[i - 1], "to": step, "kind": "pipeline_v1"})

    return {
        "schema": "orae-dependency-graph/v1",
        "nodes": nodes,
        "edges": edges,
        "installer_pipeline_v1": pipeline_chain,
    }


def scan_cache_locations() -> dict[str, Any]:
    caches: list[dict[str, Any]] = []

    def add_cache(path: Path, kind: str, safe_delete: bool) -> None:
        if not path.exists():
            return
        caches.append(
            {
                "path": _rel(path),
                "absolute_path": str(path.resolve()),
                "kind": kind,
                "safe_delete": safe_delete,
                "exists": True,
            }
        )

    add_cache(ROOT / ".pytest_cache", "pytest", True)
    add_cache(ROOT / "AstroApp" / ".expo", "expo", True)
    add_cache(ROOT / "wasm" / "target", "cargo_wasm", False)
    add_cache(ROOT / "tauri" / "src-tauri" / "target", "cargo_tauri", False)
    add_cache(ROOT / "dist" / "_proc_macro2_isolate", "rust_proc_macro_scratch", True)

    pycache_count = 0
    pycache_bytes = 0
    for path in ROOT.rglob("__pycache__"):
        if not path.is_dir() or _is_under_skipped_root(path):
            continue
        pycache_count += 1
        for child in path.rglob("*"):
            if child.is_file():
                pycache_bytes += child.stat().st_size

    return {
        "schema": "orae-cache-cleanup-report/v1",
        "cache_locations": caches,
        "pycache_dirs": pycache_count,
        "pycache_bytes": pycache_bytes,
        "recommended_deletions": [
            c["path"] for c in caches if c.get("safe_delete") and c.get("exists")
        ]
        + (["**/__pycache__"] if pycache_count else []),
    }


def build_forensics_report() -> ForensicsReport:
    ref_index = _build_reference_index()
    return ForensicsReport(
        inventory=build_inventory(ref_index),
        duplicate_systems=build_duplicate_systems(),
        dependency_graph=build_dependency_graph(),
        cache_report=scan_cache_locations(),
    )


def write_forensics_outputs(report: ForensicsReport, *, ci_dir: Path | None = None) -> dict[str, Path]:
    out = ci_dir or (ROOT / "dist" / "ci")
    out.mkdir(parents=True, exist_ok=True)

    paths = {
        "repository_inventory": out / "repository_inventory.json",
        "duplicate_systems": out / "duplicate_systems.json",
        "dependency_graph": out / "dependency_graph.json",
        "cache_cleanup_report": out / "cache_cleanup_report.json",
    }

    inventory_doc = {
        "schema": "orae-repository-inventory/v1",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "root": str(ROOT.resolve()),
        "item_count": len(report.inventory),
        "items": [item.to_dict() for item in report.inventory],
    }
    paths["repository_inventory"].write_text(
        json.dumps(inventory_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    dup_doc = {
        "schema": "orae-duplicate-systems/v1",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "systems": report.duplicate_systems,
    }
    paths["duplicate_systems"].write_text(json.dumps(dup_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    paths["dependency_graph"].write_text(
        json.dumps(report.dependency_graph, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    cache_doc = report.cache_report.copy()
    cache_doc["timestamp"] = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    paths["cache_cleanup_report"].write_text(
        json.dumps(cache_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    return paths


def main() -> int:
    report = build_forensics_report()
    paths = write_forensics_outputs(report)
    for name, path in paths.items():
        print(f"{name} -> {path.relative_to(ROOT)}")
    print(f"inventory items: {len(report.inventory)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
