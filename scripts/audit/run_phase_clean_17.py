#!/usr/bin/env python3
"""
Phase CLEAN-17 — infrastructure simplification and repository freeze.

Reorganizes scripts/, docs/, dist/ci; renames release/ → buildlib/;
archives legacy platform/experimental tooling. No V2, no protected logic changes.
"""

from __future__ import annotations

import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ARCHIVE_RELEASE_LEGACY = ROOT / "_archive" / "installer_pipeline_v1" / "release" / "clean_17_legacy"
ARCHIVE_EXPERIMENTAL = ROOT / "_archive" / "experimental_builds" / "scripts"
ARCHIVE_CI = ROOT / "_archive" / "ci_reports"
CI_CURRENT = ROOT / "dist" / "ci" / "current"

BUILD_SCRIPTS = frozenset(
    {
        "build_project.py",
        "build_release_all.py",
        "build_static_frontend.py",
        "build_tauri_release.py",
        "build_wasm_engine.py",
        "stage_mobile_wasm.py",
        "tauri_bundle.py",
    }
)

AUDIT_SCRIPTS = frozenset(
    {
        "artifact_forensics.py",
        "repository_forensics.py",
        "audit_shadow_references.py",
        "run_phase_clean_12_cleanup.py",
        "run_phase_clean_13.py",
        "run_phase_clean_14.py",
        "run_phase_clean_15.py",
        "run_phase_clean_16.py",
        "run_phase_clean_17.py",
        "archive_legacy_installs.py",
        "validate_installation.py",
    }
)

DEV_SCRIPTS = frozenset(
    {
        "orae_aevara_launcher.py",
        "generate_aevara_state.py",
        "golden_coverage.py",
        "check_frontend_dist_lock.py",
        "contract_integrity.py",
        "verify_contract_integrity.py",
        "verify_contract_parity.py",
        "convenience_drift_scan.py",
        "update_contract_freeze.py",
        "generate_tauri_icons.py",
        "generate_orae_aevara_icon.py",
        "frontend_release_purity.py",
    }
)

EXPERIMENTAL_PATTERNS = (
    "build_linux",
    "build_android",
    "build_ios",
    "build_macos",
    "ci_release_gate",
    "stage_release_tree",
    "build_installer",
    "build_aevaran",
    "aevaran_",
    "packaged_launchers",
    "build_orae_aevara",
    "build_windows_installer",
    "build_app_icon",
    "validate_windows_installer",
    "validate_windows_installer",
    "verify_embedded",
    "verify_release",
    "github_release",
    "dry_run_github",
    "linux_package",
    "distribution_lib",
    "run_phase_10",
    "run_phase11",
    "generate_phase",
    "regenerate_all",
)

VOCAB_TERMS = (
    "certified",
    "seal",
    "provenance",
    "identity",
    "installer",
    "staging",
    "package",
    "gate",
)

BUILDLIB_MODULES = (
    "wasm_copy.py",
    "hash_utils.py",
    "constants.py",
    "artifact_scan.py",
    "frontend_export_lock.py",
    "v1_retired.py",
    "__init__.py",
)


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def rename_release_to_buildlib() -> dict[str, object]:
    release_dir = ROOT / "release"
    buildlib_dir = ROOT / "buildlib"
    result: dict[str, object] = {}

    if buildlib_dir.is_dir():
        archived = collapse_buildlib_to_active_modules()
        _write_release_shims_only()
        _refresh_archived_release_shims(archived)
        result["status"] = "buildlib active; shims refreshed"
        result["collapsed_to_archive"] = archived
        if not (release_dir / "__init__.py").is_file():
            result["renamed"] = "release/ -> buildlib/ (prior run)"
        return result

    if not release_dir.is_dir():
        result["status"] = "release missing"
        return result

    shutil.move(str(release_dir), str(buildlib_dir))
    result["renamed"] = "release/ -> buildlib/"

    for path in buildlib_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        updated = text.replace("from release.", "from buildlib.").replace("import release.", "import buildlib.")
        if updated != text:
            path.write_text(updated, encoding="utf-8")

    release_dir.mkdir()
    _write_release_shims_only()

    archived = collapse_buildlib_to_active_modules()
    _refresh_archived_release_shims(archived)
    result["collapsed_to_archive"] = archived
    return result


def _write_release_shims_only() -> None:
    release_dir = ROOT / "release"
    release_dir.mkdir(exist_ok=True)
    init = release_dir / "__init__.py"
    init.write_text(
        '"""Compatibility shim — package renamed to buildlib (CLEAN-17)."""\n\n'
        "from buildlib.hash_utils import sha256_bytes, sha256_file, sha256_tree\n\n"
        '__all__ = ["sha256_bytes", "sha256_file", "sha256_tree"]\n',
        encoding="utf-8",
    )
    for mod in BUILDLIB_MODULES:
        if mod == "__init__.py":
            continue
        stub = release_dir / mod
        name = mod[:-3]
        stub.write_text(
            f'"""Shim → buildlib.{name} (CLEAN-17)."""\n'
            f"from buildlib.{name} import *  # noqa: F403\n",
            encoding="utf-8",
        )


def collapse_buildlib_to_active_modules() -> list[str]:
    """Keep only active BUILDLIB_MODULES; archive the rest."""
    buildlib_dir = ROOT / "buildlib"
    if not buildlib_dir.is_dir():
        return []
    ARCHIVE_RELEASE_LEGACY.mkdir(parents=True, exist_ok=True)
    keep = set(BUILDLIB_MODULES)
    archived: list[str] = []
    for path in sorted(buildlib_dir.glob("*.py")):
        if path.name in keep:
            continue
        dest = ARCHIVE_RELEASE_LEGACY / path.name
        if dest.exists():
            dest.unlink()
        shutil.move(str(path), str(dest))
        archived.append(path.name)
    pycache = buildlib_dir / "__pycache__"
    if pycache.is_dir():
        shutil.rmtree(pycache)
    return archived


def _refresh_archived_release_shims(archived_modules: list[str]) -> None:
    """Add release/ shims that load archived modules for tests and legacy tooling."""
    release_dir = ROOT / "release"
    release_dir.mkdir(exist_ok=True)
    archive_rel = "_archive/installer_pipeline_v1/release/clean_17_legacy"
    for mod in archived_modules:
        name = mod[:-3]
        stub = release_dir / mod
        stub.write_text(
            f'"""Shim → archived {mod} (CLEAN-17). Tests and legacy scripts only."""\n'
            "import importlib.util\n"
            "import sys\n"
            "from pathlib import Path\n\n"
            f'_ARCHIVE = Path(__file__).resolve().parents[1] / "{archive_rel}" / "{mod}"\n'
            f'_spec = importlib.util.spec_from_file_location("release._legacy_{name}", _ARCHIVE)\n'
            "if _spec is None or _spec.loader is None:\n"
            f'    raise ImportError(f"archived module not found: {{_ARCHIVE}}")\n'
            "_mod = importlib.util.module_from_spec(_spec)\n"
            "sys.modules[__name__] = _mod\n"
            "_spec.loader.exec_module(_mod)\n"
            "for _attr in dir(_mod):\n"
            '    if not _attr.startswith("_"):\n'
            "        globals()[_attr] = getattr(_mod, _attr)\n",
            encoding="utf-8",
        )


def reorganize_scripts() -> dict[str, list[str]]:
    moved: dict[str, list[str]] = {"build": [], "audit": [], "dev": [], "archived": [], "wrappers": []}
    scripts = ROOT / "scripts"
    for sub in ("build", "audit", "dev", "archive"):
        (scripts / sub).mkdir(parents=True, exist_ok=True)
    ARCHIVE_EXPERIMENTAL.mkdir(parents=True, exist_ok=True)

    for path in sorted(scripts.glob("*.py")):
        name = path.name
        if name == "run_phase_clean_17.py":
            continue
        dest_sub: str | None = None
        if name in BUILD_SCRIPTS:
            dest_sub = "build"
        elif name in AUDIT_SCRIPTS:
            dest_sub = "audit"
        elif name in DEV_SCRIPTS:
            dest_sub = "dev"
        elif any(name.startswith(p) or p in name for p in EXPERIMENTAL_PATTERNS):
            dest_sub = "archive"
        elif name.startswith("run_phase") or name.startswith("verify_") or name.startswith("build_"):
            dest_sub = "archive"

        if dest_sub == "archive":
            dest = ARCHIVE_EXPERIMENTAL / name
            if path.exists():
                if dest.exists():
                    dest.unlink()
                shutil.move(str(path), str(dest))
                moved["archived"].append(name)
            continue

        if dest_sub:
            dest = scripts / dest_sub / name
            if dest.exists():
                dest.unlink()
            shutil.move(str(path), str(dest))
            moved[dest_sub].append(name)
            if dest_sub != "archive":
                _write_script_wrapper(scripts / name, dest_sub, name)
                moved["wrappers"].append(name)
            continue

        # Unclassified root scripts → experimental archive
        dest = ARCHIVE_EXPERIMENTAL / name
        if dest.exists():
            dest.unlink()
        shutil.move(str(path), str(dest))
        moved["archived"].append(name)

    _fix_build_script_imports()

    self_path = scripts / "run_phase_clean_17.py"
    if self_path.is_file():
        dest = scripts / "audit" / "run_phase_clean_17.py"
        if dest.exists():
            dest.unlink()
        shutil.move(str(self_path), str(dest))
        _write_script_wrapper(self_path, "audit", "run_phase_clean_17.py")
        moved["audit"].append("run_phase_clean_17.py")
        moved["wrappers"].append("run_phase_clean_17.py")

    return moved


def _write_script_wrapper(wrapper: Path, subdir: str, name: str) -> None:
    module = name[:-3]
    wrapper.write_text(
        f'#!/usr/bin/env python3\n"""Wrapper → scripts/{subdir}/{name} (CLEAN-17)."""\n\n'
        f"import runpy\nimport sys\nfrom pathlib import Path\n\n"
        f'ROOT = Path(__file__).resolve().parents[1]\n'
        f'target = ROOT / "scripts" / "{subdir}" / "{name}"\n'
        f"sys.exit(runpy.run_path(str(target), run_name='__main__') or 0)\n",
        encoding="utf-8",
    )


def _fix_build_script_imports() -> None:
    build_dir = ROOT / "scripts" / "build"
    replacements = (
        ("from release.", "from buildlib."),
        ("import release.", "import buildlib."),
        ('ROOT / "scripts" / "build_wasm_engine.py"', 'ROOT / "scripts" / "build" / "build_wasm_engine.py"'),
        ('ROOT / "scripts" / "stage_mobile_wasm.py"', 'ROOT / "scripts" / "build" / "stage_mobile_wasm.py"'),
        ('ROOT / "scripts" / "build_static_frontend.py"', 'ROOT / "scripts" / "build" / "build_static_frontend.py"'),
        ('ROOT / "scripts" / "build_tauri_release.py"', 'ROOT / "scripts" / "build" / "build_tauri_release.py"'),
        ("sys.path.insert(0, str(ROOT / \"scripts\"))", "sys.path.insert(0, str(ROOT / \"scripts\" / \"build\"))"),
        ("scripts/stage_mobile_wasm.py", "scripts/build/stage_mobile_wasm.py"),
        ("scripts/build_wasm_engine.py", "scripts/build/build_wasm_engine.py"),
    )
    for path in build_dir.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for old, new in replacements:
            text = text.replace(old, new)
        path.write_text(text, encoding="utf-8")

    project = build_dir / "build_project.py"
    if project.is_file():
        text = project.read_text(encoding="utf-8")
        for script in (
            "build_wasm_engine.py",
            "stage_mobile_wasm.py",
            "build_static_frontend.py",
            "build_tauri_release.py",
        ):
            text = text.replace(
                f'ROOT / "scripts" / "{script}"',
                f'ROOT / "scripts" / "build" / "{script}"',
            )
        project.write_text(text, encoding="utf-8")

    for subdir in ("build", "audit", "dev"):
        sub = ROOT / "scripts" / subdir
        if not sub.is_dir():
            continue
        for path in sub.glob("*.py"):
            text = path.read_text(encoding="utf-8")
            updated = re.sub(
                r"ROOT = Path\(__file__\)\.resolve\(\)\.parents\[1\]",
                "ROOT = Path(__file__).resolve().parents[2]",
                text,
            )
            for old, new in (
                ("from release.", "from buildlib."),
                ("import release.", "import buildlib."),
            ):
                updated = updated.replace(old, new)
            if updated != text:
                path.write_text(updated, encoding="utf-8")


def archive_ci_reports() -> dict[str, list[str]]:
    ci = ROOT / "dist" / "ci"
    if not ci.is_dir():
        return {"archived": [], "current": []}
    stamp_dir = ARCHIVE_CI / _stamp()
    stamp_dir.mkdir(parents=True, exist_ok=True)
    archived: list[str] = []
    for path in sorted(ci.glob("*.json")):
        if path.parent.name == "current":
            continue
        dest = stamp_dir / path.name
        shutil.move(str(path), str(dest))
        archived.append(_rel(path))

    CI_CURRENT.mkdir(parents=True, exist_ok=True)
    current: list[str] = []
    for path in sorted(stamp_dir.glob("*.json")):
        dest = CI_CURRENT / path.name
        shutil.copy2(path, dest)
        current.append(_rel(dest))
    return {"archived": archived, "current": current, "archive_dir": _rel(stamp_dir)}


def reorganize_docs() -> dict[str, list[str]]:
    docs = ROOT / "docs"
    moved: dict[str, list[str]] = {"architecture": [], "development": [], "calendar": [], "cosmology": [], "archive": []}
    for sub in moved:
        (docs / sub).mkdir(parents=True, exist_ok=True)

    arch_names = {
        "REPOSITORY_CONSTITUTION.md",
        "ARCHITECTURE_LOCK.md",
        "ARCHITECTURE_HISTORY.md",
        "PROJECT_TOPOLOGY.md",
    }
    dev_names = {
        "ORAE_AEVARA_BUILD_PIPELINE.md",
        "RELEASE_TOOLCHAIN_SETUP.md",
        "ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md",
        "BUILD_GRAPH.md",
    }

    for path in list(docs.glob("*.md")):
        name = path.name
        if name.startswith("CALENDAR_"):
            dest = docs / "calendar" / name
            shutil.move(str(path), str(dest))
            moved["calendar"].append(name)
        elif name.startswith("COSMOLOGY_"):
            dest = docs / "cosmology" / name
            shutil.move(str(path), str(dest))
            moved["cosmology"].append(name)
        elif name in arch_names:
            dest = docs / "architecture" / name
            shutil.move(str(path), str(dest))
            moved["architecture"].append(name)
        elif name in dev_names:
            dest = docs / "development" / name
            shutil.move(str(path), str(dest))
            moved["development"].append(name)
        elif name.startswith("PHASE") or "CLEAN" in name:
            dest = docs / "archive" / name
            shutil.move(str(path), str(dest))
            moved["archive"].append(name)
        else:
            dest = docs / "archive" / name
            shutil.move(str(path), str(dest))
            moved["archive"].append(name)

    return moved


def archive_experimental_infrastructure() -> list[str]:
    archived: list[str] = []
    ARCHIVE_EXPERIMENTAL.mkdir(parents=True, exist_ok=True)
    packaging_build = ROOT / "packaging" / "build"
    if packaging_build.is_dir():
        dest = ROOT / "_archive" / "experimental_builds" / "packaging_build"
        if dest.exists():
            shutil.rmtree(dest)
        shutil.move(str(packaging_build), str(dest))
        archived.append("packaging/build")
    return archived


def vocabulary_audit() -> dict:
    hits: list[dict] = []
    scan_roots = [ROOT / "buildlib", ROOT / "scripts" / "build", ROOT / "AstroApp" / "src"]
    for term in VOCAB_TERMS:
        term_hits: list[dict] = []
        for base in scan_roots:
            if not base.is_dir():
                continue
            for path in base.rglob("*"):
                if not path.is_file() or path.suffix not in {".py", ".ts", ".tsx"}:
                    continue
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
                if term.lower() not in text.lower():
                    continue
                classification = _classify_vocab(_rel(path), term)
                term_hits.append({"path": _rel(path), "classification": classification})
                if len(term_hits) >= 10:
                    break
        hits.append({"term": term, "hits": term_hits[:10]})
    return {"schema": "orae-vocabulary-audit-clean17/v1", "timestamp": _now(), "terms": hits}


def _classify_vocab(rel: str, term: str) -> str:
    if rel.startswith("_archive/"):
        return "ARCHIVED"
    if rel.startswith("AstroApp/src/runtime"):
        return "ACTIVE"
    if rel.startswith("buildlib/wasm_copy") and term == "certified":
        return "SAFE_TO_RENAME"
    if "installer" in rel or "v1_retired" in rel:
        return "HISTORICAL"
    return "ACTIVE"


def write_build_graph() -> Path:
    path = ROOT / "docs" / "development" / "BUILD_GRAPH.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    content = """# Orae Aevara — Production Build Graph

**Phase CLEAN-17** · Authoritative minimal build chain. Installer Pipeline V2 plugs into this graph.

No certification. No installer. No staging. No manifests. No provenance rebaking.

---

## Build graph

```
scripts/build/build_project.py
        │
        ├─► scripts/build/build_wasm_engine.py
        │         └─► dist/wasm/engine.wasm          [CANONICAL WASM]
        │
        ├─► scripts/build/stage_mobile_wasm.py
        │         └─► AstroApp/assets/wasm/          [mobile input mirror]
        │
        ├─► scripts/build/build_static_frontend.py
        │         └─► frontend/dist/                   [CANONICAL FRONTEND]
        │
        └─► scripts/build/build_tauri_release.py
                  └─► dist/desktop-tauri/              [CANONICAL DESKTOP BUNDLE]
```

**END** — no further build steps in production.

---

## Artifact ownership

| Artifact | Canonical path | Producer | Mirrors (copied, not authoritative) |
|----------|----------------|----------|-------------------------------------|
| WASM engine | `dist/wasm/engine.wasm` | `build_wasm_engine.py` | `AstroApp/assets/wasm/`, `frontend/dist/assets/wasm/`, `dist/desktop-tauri/assets/` |
| Static UI | `frontend/dist/` | `build_static_frontend.py` | `dist/desktop-tauri/frontend/dist/` |
| Desktop shell | `dist/desktop-tauri/tauri/OraeAevara.exe` | `build_tauri_release.py` | — |

---

## Shared utilities

Python build helpers live in **`buildlib/`** (formerly `release/`).

| Module | Role |
|--------|------|
| `buildlib/wasm_copy.py` | Copy WASM from canonical dist; verify freeze lock |
| `buildlib/hash_utils.py` | SHA256 helpers |
| `buildlib/artifact_scan.py` | Frontend purity scan |
| `buildlib/frontend_export_lock.py` | Export directory guard |
| `buildlib/v1_retired.py` | V1 retirement guard |

The `release/` package is a **compatibility shim** only.

---

## Command

```bash
python scripts/build_project.py
# or
python scripts/build/build_project.py
```

---

## Explicitly out of scope (archived)

- Windows/Linux/iOS/Android platform installers
- CI release gates, certification, provenance rebaking
- Staging trees (`OraeAevara_staging`, `dist/windows/`)
- Install manifests, FPR, runtime identity **writers**

See `_archive/experimental_builds/` and `_archive/installer_pipeline_v1/`.
"""
    path.write_text(content, encoding="utf-8")
    return path


def verify_build_chain() -> list[str]:
    errors: list[str] = []
    for mod in ("buildlib.wasm_copy", "buildlib.hash_utils", "buildlib.artifact_scan"):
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
    return errors


def main() -> int:
    print("Phase CLEAN-17 — infrastructure simplification...\n")

    rename_result = rename_release_to_buildlib()
    print(f"  buildlib rename: {rename_result}")

    scripts_result = reorganize_scripts()
    print(f"  scripts: build={len(scripts_result['build'])}, audit={len(scripts_result['audit'])}, "
          f"dev={len(scripts_result['dev'])}, archived={len(scripts_result['archived'])}")

    infra_archived = archive_experimental_infrastructure()
    ci_result = archive_ci_reports()
    docs_result = reorganize_docs()
    build_graph = write_build_graph()
    vocab = vocabulary_audit()
    errors = verify_build_chain()

    # Regenerate inventory
    sys.path.insert(0, str(ROOT / "scripts" / "audit"))
    try:
        from artifact_forensics import run_all_audits
        from repository_forensics import build_forensics_report, write_forensics_outputs

        audit_paths = run_all_audits()
        forensics_paths = write_forensics_outputs(build_forensics_report(), ci_dir=CI_CURRENT)
    except Exception as exc:  # noqa: BLE001
        audit_paths = {}
        forensics_paths = {}
        errors.append(f"audit regen: {exc}")

    report = {
        "schema": "orae-clean-17-report/v1",
        "timestamp": _now(),
        "release_renamed_to_buildlib": rename_result,
        "scripts_reorganized": scripts_result,
        "infrastructure_archived": infra_archived,
        "ci_reports": ci_result,
        "docs_reorganized": docs_result,
        "build_graph": _rel(build_graph),
        "vocabulary_audit": vocab,
        "verification_errors": errors,
        "unknown_deferred": [
            "tests/ still import release.* shims — intentional backward compatibility",
            "README.md links may point to old docs paths — update as needed",
        ],
    }

    CI_CURRENT.mkdir(parents=True, exist_ok=True)
    report_path = CI_CURRENT / "clean_17_report.json"
    report_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    vocab_path = CI_CURRENT / "vocabulary_audit.json"
    vocab_path.write_text(json.dumps(vocab, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    infra_path = CI_CURRENT / "infrastructure_simplification_report.json"
    infra_path.write_text(
        json.dumps(
            {
                "schema": "orae-infrastructure-simplification/v1",
                "timestamp": _now(),
                "archived_script_count": len(scripts_result.get("archived", [])),
                "buildlib_rename": True,
                "ci_archive": ci_result.get("archive_dir"),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"\nclean_17_report -> {_rel(report_path)}")
    if errors:
        print("VERIFICATION ERRORS:", file=sys.stderr)
        for e in errors:
            print(f"  x {e}", file=sys.stderr)
        return 1
    print("Phase CLEAN-17 complete. Repository structurally frozen for V2 design.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
