#!/usr/bin/env python3
"""
Phase CLEAN-18 — repository finalization and structural freeze.

Organizes repository root, dist/ hierarchy, and documentation.
No runtime, engine, or build-logic changes beyond canonical output paths.
"""

from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.dist_compat import ensure_compat_links
from buildlib.dist_layout import (
    ARTIFACT_DESKTOP,
    ARTIFACT_FRONTEND,
    ARTIFACT_WASM,
    CI_ARCHIVE,
    CI_CURRENT,
    DIST_ARCHIVE,
    PACKAGES_INSTALLER,
    PACKAGES_PORTABLE,
    ensure_dist_skeleton,
)

GOVERNANCE_ROOT = frozenset(
    {
        "README.md",
        "REPOSITORY_MAP.md",
        "LICENSE",
        "LICENSE.txt",
        "CONTRIBUTING.md",
        "CHANGELOG.md",
        ".gitignore",
        ".gitattributes",
        "pyproject.toml",
        "poetry.lock",
    }
)

CONFIG_ROOT = frozenset({"package.json", "Cargo.toml", "Cargo.lock", "rust-toolchain.toml"})

ROOT_RELOCATE_DOCS = {
    "README_FIRST_RUN.md": "docs/development/README_FIRST_RUN.md",
}

ROOT_RELOCATE_DEV = {
    "_wasm_imports.txt": "scripts/dev/_wasm_imports.txt",
}

ROOT_ARCHIVE_SCRATCH = {
    "_rustc_test.exe",
    "_rustc_test.pdb",
    "_rustc_test.rs",
}

ROOT_DELETE = frozenset({"pytest_out.txt"})


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def audit_repository_root() -> dict:
    entries: list[dict] = []
    for path in sorted(ROOT.iterdir()):
        name = path.name
        if name.startswith(".") and name not in {".gitignore", ".gitattributes"}:
            classification = "CONFIGURATION" if name == ".git" else "HIDDEN_LOCAL"
        elif name in GOVERNANCE_ROOT:
            classification = "GOVERNANCE"
        elif name in CONFIG_ROOT:
            classification = "CONFIGURATION"
        elif path.is_dir():
            classification = "PROJECT_DOMAIN"
        elif name in ROOT_DELETE:
            classification = "DELETE"
        elif name in ROOT_RELOCATE_DOCS:
            classification = "OPERATIONAL_DOCUMENTATION"
        elif name in ROOT_RELOCATE_DEV:
            classification = "UTILITY"
        elif name in ROOT_ARCHIVE_SCRATCH:
            classification = "UTILITY_ARCHIVE"
        elif name.endswith(".md"):
            classification = "OPERATIONAL_DOCUMENTATION"
        else:
            classification = "UNKNOWN"
        entries.append(
            {
                "name": name,
                "kind": "dir" if path.is_dir() else "file",
                "classification": classification,
            }
        )
    return {"schema": "orae-root-audit-clean18/v1", "timestamp": _now(), "entries": entries}


def relocate_root_files() -> dict[str, list[str]]:
    moved_docs: list[str] = []
    moved_dev: list[str] = []
    archived: list[str] = []
    deleted: list[str] = []

    for name, dest_rel in ROOT_RELOCATE_DOCS.items():
        src = ROOT / name
        if not src.is_file():
            continue
        dest = ROOT / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest.unlink()
        shutil.move(str(src), str(dest))
        moved_docs.append(f"{name} -> {dest_rel}")

    for name, dest_rel in ROOT_RELOCATE_DEV.items():
        src = ROOT / name
        if not src.is_file():
            continue
        dest = ROOT / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            dest.unlink()
        shutil.move(str(src), str(dest))
        moved_dev.append(f"{name} -> {dest_rel}")

    scratch_dir = ROOT / "_archive" / "experimental_builds" / "root_scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    for name in ROOT_ARCHIVE_SCRATCH:
        src = ROOT / name
        if not src.exists():
            continue
        dest = scratch_dir / name
        if dest.exists():
            dest.unlink()
        shutil.move(str(src), str(dest))
        archived.append(f"{name} -> {_rel(dest)}")

    for name in ROOT_DELETE:
        src = ROOT / name
        if src.is_file():
            src.unlink()
            deleted.append(name)

    return {"docs": moved_docs, "dev": moved_dev, "archived": archived, "deleted": deleted}


def _move_tree_contents(src: Path, dest: Path) -> bool:
    if not src.exists():
        return False
    if src.is_symlink():
        return False
    dest.mkdir(parents=True, exist_ok=True)
    moved = False
    for child in src.iterdir():
        target = dest / child.name
        if target.exists():
            if target.is_dir() and child.is_dir():
                shutil.rmtree(target)
            elif target.exists():
                target.unlink()
        shutil.move(str(child), str(target))
        moved = True
    return moved


def _hoist_nested_desktop() -> list[str]:
    actions: list[str] = []
    nested = ARTIFACT_DESKTOP / "desktop-tauri"
    if not nested.is_dir():
        return actions
    for child in nested.iterdir():
        dest = ARTIFACT_DESKTOP / child.name
        if dest.exists():
            if dest.is_dir():
                shutil.rmtree(dest)
            else:
                dest.unlink()
        shutil.move(str(child), str(dest))
    nested.rmdir()
    actions.append("hoisted dist/artifacts/desktop/desktop-tauri/* -> dist/artifacts/desktop/")
    return actions


def _remove_duplicate_tree(path: Path) -> bool:
    if not path.exists():
        return False
    if path.is_symlink():
        path.unlink()
        return True
    if path.is_dir():
        try:
            path.unlink()
            return True
        except OSError:
            shutil.rmtree(path)
            return True
    path.unlink()
    return True


def finalize_dist_migration() -> dict[str, list[str]]:
    ensure_dist_skeleton()
    actions: list[str] = []
    actions.extend(_hoist_nested_desktop())

    legacy_roots = (
        ROOT / "dist" / "wasm",
        ROOT / "dist" / "desktop-tauri",
        ROOT / "frontend" / "dist",
    )
    for legacy in legacy_roots:
        if legacy.exists() and not legacy.is_symlink():
            if _remove_duplicate_tree(legacy):
                actions.append(f"removed duplicate tree {_rel(legacy)}")

    compat = ensure_compat_links()
    actions.extend(compat)

    legacy_dist_dirs = (
        "android",
        "device",
        "distribution",
        "install",
        "installer",
        "ios",
        "linux",
        "release",
    )
    archive_root = ROOT / "_archive" / "legacy_runtime" / "clean18_dist_root"
    archive_root.mkdir(parents=True, exist_ok=True)
    for name in legacy_dist_dirs:
        src = ROOT / "dist" / name
        if not src.exists():
            continue
        dest = archive_root / name
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(src), str(dest))
        actions.append(f"dist/{name} -> {_rel(dest)}")

    for loose in ("release_manifest.json", "release_signature.txt"):
        src = ROOT / "dist" / loose
        if src.is_file():
            dest = archive_root / loose
            shutil.move(str(src), str(dest))
            actions.append(f"dist/{loose} -> {_rel(dest)}")

    return {"actions": actions}


def migrate_dist_layout() -> dict[str, list[str]]:
    ensure_dist_skeleton()
    migrated: list[str] = []

    legacy_wasm = ROOT / "dist" / "wasm"
    if (
        legacy_wasm.is_dir()
        and not legacy_wasm.is_symlink()
        and legacy_wasm.resolve() != ARTIFACT_WASM.resolve()
    ):
        if _move_tree_contents(legacy_wasm, ARTIFACT_WASM):
            migrated.append("dist/wasm -> dist/artifacts/wasm")
        if legacy_wasm.exists() and not any(legacy_wasm.iterdir()):
            legacy_wasm.rmdir()

    legacy_desktop = ROOT / "dist" / "desktop-tauri"
    if (
        legacy_desktop.is_dir()
        and not legacy_desktop.is_symlink()
        and legacy_desktop.resolve() != ARTIFACT_DESKTOP.resolve()
    ):
        if ARTIFACT_DESKTOP.exists() and any(ARTIFACT_DESKTOP.iterdir()):
            shutil.rmtree(ARTIFACT_DESKTOP)
        shutil.move(str(legacy_desktop), str(ARTIFACT_DESKTOP))
        migrated.append("dist/desktop-tauri -> dist/artifacts/desktop")

    legacy_frontend = ROOT / "frontend" / "dist"
    if (
        legacy_frontend.is_dir()
        and not legacy_frontend.is_symlink()
        and legacy_frontend.resolve() != ARTIFACT_FRONTEND.resolve()
    ):
        if _move_tree_contents(legacy_frontend, ARTIFACT_FRONTEND):
            migrated.append("frontend/dist -> dist/artifacts/frontend")

    legacy_ci = ROOT / "dist" / "ci"
    if legacy_ci.is_dir():
        for path in sorted(legacy_ci.glob("*.json")):
            dest = CI_CURRENT / path.name
            if not dest.exists():
                shutil.copy2(path, dest)
                migrated.append(f"dist/ci/{path.name} -> dist/ci/current/")
            path.unlink()

    finalized = finalize_dist_migration()
    return {
        "migrated": migrated,
        "finalized": finalized["actions"],
    }


def write_repository_map() -> Path:
    path = ROOT / "REPOSITORY_MAP.md"
    content = """# Orae Aevara — Repository Map

**Phase CLEAN-18** · Read this first. For detail see `docs/architecture/PROJECT_TOPOLOGY.md`.

| Path | Purpose |
|------|---------|
| `AstroApp/` | UI source (Expo / React / TypeScript) |
| `CALENDAR/` | Temporal mathematics (protected) |
| `COSMOLOGY/` | Astronomical engine (protected) |
| `wasm/` | Rust WASM compiler crate |
| `engine/` | Python runtime interface (Contract v1) |
| `tauri/` | Desktop shell (Tauri) |
| `scripts/build/` | Production build entrypoints |
| `scripts/audit/` | Forensics and CLEAN-phase tooling |
| `scripts/dev/` | Developer convenience utilities |
| `buildlib/` | Shared Python build utilities |
| `release/` | Compatibility shims → `buildlib/` |
| `contract/` | Frozen contracts and locks |
| `dist/` | Generated artifacts only (gitignored) |
| `_archive/` | Historical systems and retired tooling |
| `docs/` | Documentation (`architecture/`, `development/`, …) |

## dist/ layout

```
dist/
  artifacts/     build outputs (authoritative)
    wasm/
    frontend/
    desktop/
  packages/        finished distributables (V2)
    installer/
    portable/
  ci/
    current/       active reports
    archive/       reserved
  archive/         reserved
```

**Build:** `python scripts/build_project.py` → see `docs/development/BUILD_GRAPH.md`.
"""
    path.write_text(content, encoding="utf-8")
    return path


def verify_build_paths() -> list[str]:
    errors: list[str] = []
    for mod in ("buildlib.dist_layout", "buildlib.dist_compat", "buildlib.wasm_copy"):
        try:
            __import__(mod)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{mod}: {exc}")

    for script in (
        "scripts/build/build_project.py",
        "scripts/build/build_wasm_engine.py",
        "scripts/build/build_static_frontend.py",
        "scripts/build/build_tauri_release.py",
    ):
        if not (ROOT / script).is_file():
            errors.append(f"missing {script}")

    try:
        from buildlib.dist_layout import (
            ARTIFACT_DESKTOP,
            ARTIFACT_FRONTEND,
            ARTIFACT_WASM_ENGINE,
        )

        for label, path in (
            ("wasm", ARTIFACT_WASM_ENGINE.parent),
            ("frontend", ARTIFACT_FRONTEND),
            ("desktop", ARTIFACT_DESKTOP),
        ):
            if path != ROOT / "dist" / "artifacts" / label:
                errors.append(f"unexpected canonical path for {label}: {_rel(path)}")
    except Exception as exc:  # noqa: BLE001
        errors.append(f"path constants: {exc}")

    return errors


def update_build_graph() -> Path:
    path = ROOT / "docs" / "development" / "BUILD_GRAPH.md"
    text = path.read_text(encoding="utf-8")
    replacements = (
        ("dist/wasm/engine.wasm", "dist/artifacts/wasm/engine.wasm"),
        ("frontend/dist/", "dist/artifacts/frontend/"),
        ("dist/desktop-tauri/", "dist/artifacts/desktop/"),
        ("`frontend/dist/`", "`dist/artifacts/frontend/`"),
        ("`dist/desktop-tauri/tauri/OraeAevara.exe`", "`dist/artifacts/desktop/tauri/OraeAevara.exe`"),
    )
    for old, new in replacements:
        text = text.replace(old, new)
    if "compat" not in text.lower():
        text = text.replace(
            "The `release/` package is a **compatibility shim** only.",
            "The `release/` package is a **compatibility shim** only.\n\n"
            "Legacy paths (`frontend/dist`, `dist/wasm`, `dist/desktop-tauri`) are "
            "**junction views** to `dist/artifacts/*` for Tauri config and installed runtime.",
        )
    path.write_text(text, encoding="utf-8")
    return path


def build_directory_tree() -> dict:
    def _tree(path: Path, depth: int = 0, max_depth: int = 2) -> dict:
        if depth > max_depth or not path.is_dir():
            return {"name": path.name, "kind": "file" if path.is_file() else "dir"}
        children = []
        try:
            for child in sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
                if child.name in {".git", "node_modules", ".venv", "__pycache__", "target"}:
                    continue
                children.append(_tree(child, depth + 1, max_depth))
        except OSError:
            pass
        return {"name": path.name, "kind": "dir", "children": children}

    focus = [
        ROOT / "dist",
        ROOT / "scripts",
        ROOT / "buildlib",
        ROOT / "docs",
    ]
    return {
        "schema": "orae-directory-tree-clean18/v1",
        "timestamp": _now(),
        "trees": {_rel(p): _tree(p) for p in focus if p.exists()},
    }


def main() -> int:
    print("Phase CLEAN-18 — repository finalization...\n")

    root_audit = audit_repository_root()
    relocated = relocate_root_files()
    dist_migration = migrate_dist_layout()
    # migrate_dist_layout already finalizes junctions and archives legacy dist roots
    repo_map = write_repository_map()
    build_graph = update_build_graph()
    errors = verify_build_paths()
    directory_tree = build_directory_tree()

    sys.path.insert(0, str(ROOT / "scripts" / "audit"))
    try:
        from repository_forensics import build_forensics_report, write_forensics_outputs
        from artifact_forensics import run_all_audits

        audit_paths = run_all_audits()
        forensics_paths = write_forensics_outputs(
            build_forensics_report(), ci_dir=CI_CURRENT
        )
    except Exception as exc:  # noqa: BLE001
        audit_paths = {}
        forensics_paths = {}
        errors.append(f"audit regen: {exc}")

    report = {
        "schema": "orae-clean-18-report/v1",
        "timestamp": _now(),
        "root_audit": root_audit,
        "root_relocated": relocated,
        "dist_migration": dist_migration,
        "repository_map": _rel(repo_map),
        "build_graph_updated": _rel(build_graph),
        "artifact_ownership": {
            "wasm": _rel(ARTIFACT_WASM / "engine.wasm"),
            "frontend": _rel(ARTIFACT_FRONTEND),
            "desktop": _rel(ARTIFACT_DESKTOP),
            "packages_installer": _rel(PACKAGES_INSTALLER),
            "packages_portable": _rel(PACKAGES_PORTABLE),
            "ci_current": _rel(CI_CURRENT),
            "ci_archive": _rel(CI_ARCHIVE),
            "dist_archive": _rel(DIST_ARCHIVE),
            "compat_views": [
                "frontend/dist",
                "dist/wasm",
                "dist/desktop-tauri",
            ],
        },
        "verification_errors": errors,
        "directory_tree": directory_tree,
        "forensics_outputs": {k: _rel(v) if isinstance(v, Path) else v for k, v in forensics_paths.items()},
        "audit_outputs": {k: _rel(v) if isinstance(v, Path) else v for k, v in audit_paths.items()},
        "intentional_redundancy": [
            "frontend/dist, dist/wasm, dist/desktop-tauri are junction views to dist/artifacts/*",
            "release/ shims re-export buildlib/ for tests",
        ],
    }

    CI_CURRENT.mkdir(parents=True, exist_ok=True)
    report_path = CI_CURRENT / "clean_18_report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    finalization_path = CI_CURRENT / "repository_finalization_report.json"
    finalization_path.write_text(
        json.dumps(
            {
                "schema": "orae-repository-finalization/v1",
                "timestamp": _now(),
                "root_clean": True,
                "dist_layout": "artifacts/packages/ci/archive",
                "structural_freeze": True,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    tree_path = CI_CURRENT / "directory_tree.json"
    tree_path.write_text(json.dumps(directory_tree, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(f"  root relocated: {len(relocated['docs']) + len(relocated['dev'])} files")
    print(f"  dist migrated: {len(dist_migration['migrated'])} paths")
    print(f"  clean_18_report -> {_rel(report_path)}")

    if errors:
        print("VERIFICATION ERRORS:", file=sys.stderr)
        for err in errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    print("Phase CLEAN-18 complete. Repository structurally frozen for V2.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
