#!/usr/bin/env python3
"""
Phase CLEAN-14 — quarantine Installer Pipeline V1, audit mutations, generate reports.

Does NOT modify application logic (CALENDAR, COSMOLOGY, AstroApp runtime, Tauri source).
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import shutil
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.v1_retired import (
    ARCHIVE_ROOT,
    make_retired_module_stub,
    make_retired_script_stub,
)

ARCHIVE = ROOT / "_archive" / "installer_pipeline_v1"
CI_DIR = ROOT / "dist" / "ci"

V1_SCRIPTS = (
    "build_windows_installer.py",
    "build_orae_aevara_package.py",
    "build_orae_aevara_exe.py",
    "build_app_icon_ico.py",
    "packaged_launchers.py",
    "validate_windows_installer_protocol.py",
    "validate_installation.py",
    "_finalize_frontend_dist.py",
    "run_phase_clean_12_cleanup.py",
)

V1_RELEASE_MODULES = (
    "install_manifest.py",
    "frontend_bake_sync.py",
    "frontend_provenance.py",
    "runtime_identity.py",
    "build_provenance_gate.py",
    "embedded_frontend_cert.py",
    "installer_seal.py",
    "frontend_bundle_hygiene.py",
    "installer_assets.py",
)

V1_PACKAGING = (
    "packaging/windows/OraeAevara.iss",
    "packaging/windows/OraeAevaraLauncher.cs",
)

ACTIVE_BUILD_SCRIPTS = (
    "scripts/build_wasm_engine.py",
    "scripts/stage_mobile_wasm.py",
    "scripts/build_static_frontend.py",
    "scripts/build_tauri_release.py",
    "scripts/tauri_bundle.py",
)

MUTATION_TARGETS = (
    "frontend/dist",
    "dist/",
    "AstroApp/assets",
    "OraeAevara_staging",
    "desktop-tauri",
)

WRITE_PATTERNS = (
    re.compile(r"\.write_text\s*\("),
    re.compile(r"\.write_bytes\s*\("),
    re.compile(r"shutil\.copy2?\s*\("),
    re.compile(r"shutil\.move\s*\("),
    re.compile(r"shutil\.copytree\s*\("),
    re.compile(r"shutil\.rmtree\s*\("),
    re.compile(r"json\.dump\s*\("),
    re.compile(r"\.replace\s*\("),
    re.compile(r"Path\([^)]*\)\.write_"),
)


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _quarantine_file(rel: str, *, archive_subdir: str, dry_run: bool) -> None:
    src = ROOT / rel.replace("/", "\\")
    if not src.is_file():
        return
    dest = ARCHIVE / archive_subdir / Path(rel).name
    print(f"{'would archive' if dry_run else 'archiving'}: {rel} -> {_rel(dest)}")
    if dry_run:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists():
        dest.unlink()
    shutil.move(str(src), str(dest))


def _install_script_stub(script_name: str, *, dry_run: bool) -> None:
    stub_path = ROOT / "scripts" / script_name
    content = make_retired_script_stub(script_name)
    print(f"{'would stub' if dry_run else 'stubbing'}: scripts/{script_name}")
    if not dry_run:
        stub_path.write_text(content, encoding="utf-8")


def _install_release_stub(module_name: str, *, dry_run: bool) -> None:
    stub_path = ROOT / "release" / module_name
    module_id = f"release.{module_name[:-3]}"
    content = make_retired_module_stub(module_id)
    print(f"{'would stub' if dry_run else 'stubbing'}: release/{module_name}")
    if not dry_run:
        stub_path.write_text(content, encoding="utf-8")


def quarantine_v1(*, dry_run: bool) -> dict[str, list[str]]:
    moved: dict[str, list[str]] = {"scripts": [], "release": [], "packaging": []}

    for name in V1_SCRIPTS:
        rel = f"scripts/{name}"
        if (ROOT / "scripts" / name).is_file():
            _quarantine_file(rel, archive_subdir="scripts", dry_run=dry_run)
            moved["scripts"].append(rel)
        _install_script_stub(name, dry_run=dry_run)

    for name in V1_RELEASE_MODULES:
        rel = f"release/{name}"
        if (ROOT / "release" / name).is_file():
            _quarantine_file(rel, archive_subdir="release", dry_run=dry_run)
            moved["release"].append(rel)
        _install_release_stub(name, dry_run=dry_run)

    for rel in V1_PACKAGING:
        if (ROOT / rel.replace("/", "\\")).is_file():
            sub = "packaging/windows"
            src = ROOT / rel.replace("/", "\\")
            dest = ARCHIVE / sub / src.name
            print(f"{'would archive' if dry_run else 'archiving'}: {rel}")
            if not dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dest))
            moved["packaging"].append(rel)

    return moved


def _classify_mutation(path: Path, line: str) -> str:
    rel = _rel(path)
    if rel in ACTIVE_BUILD_SCRIPTS or rel.endswith("release/wasm_sync.py"):
        return "required_production_build"
    if rel.startswith("_archive/") or rel.startswith("legacy/"):
        return "legacy_v1_behavior"
    if rel.startswith("scripts/build_wasm_engine") or rel.startswith("scripts/stage_mobile_wasm"):
        return "required_production_build"
    if rel.startswith("scripts/build_static_frontend") or rel.startswith("scripts/tauri_bundle"):
        return "required_production_build"
    if rel.startswith("scripts/build_tauri_release"):
        return "required_production_build"
    if any(rel.startswith(p) for p in ("release/", "scripts/")):
        if "test" in rel.lower() or "audit" in rel.lower():
            return "legacy_v1_behavior"
        if rel.startswith("_archive/"):
            return "legacy_v1_behavior"
        return "legacy_v1_behavior"
    if rel.startswith(("CALENDAR/", "COSMOLOGY/", "AstroApp/src/")):
        return "unknown"
    return "unknown"


def audit_artifact_mutations() -> dict[str, Any]:
    """Classify remaining artifact mutation paths by file and known write targets."""
    file_specs: list[dict[str, str]] = [
        ("scripts/build_wasm_engine.py", "dist/wasm/engine.wasm, wasm/golden", "required_production_build"),
        ("scripts/stage_mobile_wasm.py", "AstroApp/assets/wasm/", "required_production_build"),
        ("scripts/build_static_frontend.py", "frontend/dist/", "required_production_build"),
        ("scripts/tauri_bundle.py", "dist/desktop-tauri/", "required_production_build"),
        ("scripts/build_tauri_release.py", "dist/desktop-tauri/ (via tauri_bundle)", "required_production_build"),
        ("release/wasm_copy.py", "frontend/dist, staging wasm mirrors", "required_production_build"),
        ("scripts/build_linux_release.py", "dist/linux/", "legacy_v1_behavior"),
        ("scripts/build_android_release.py", "dist/android/", "legacy_v1_behavior"),
        ("scripts/build_ios_release.py", "dist/ios/, AstroApp/assets copies", "legacy_v1_behavior"),
        ("scripts/stage_release_tree.py", "dist/release/", "legacy_v1_behavior"),
        ("scripts/ci_release_gate.py", "dist/ci/ certification outputs", "legacy_v1_behavior"),
        ("release/manifest_builder.py", "dist/release_manifest.json", "legacy_v1_behavior"),
        ("scripts/build_aevaran_distribution.py", "dist/distribution/", "legacy_v1_behavior"),
        ("scripts/build_installer_manifests.py", "dist/installer/", "legacy_v1_behavior"),
        ("_archive/installer_pipeline_v1/scripts/build_windows_installer.py", "dist/OraeAevara_staging, dist/windows/", "legacy_v1_behavior"),
        ("_archive/installer_pipeline_v1/release/frontend_provenance.py", "frontend/dist/.orae-frontend-provenance.json", "legacy_v1_behavior"),
        ("_archive/installer_pipeline_v1/release/runtime_identity.py", "release/runtime_identity.json, frontend/dist/", "legacy_v1_behavior"),
        ("_archive/installer_pipeline_v1/release/install_manifest.py", "install_manifest.json", "legacy_v1_behavior"),
    ]

    mutations: list[dict[str, Any]] = []
    for rel, targets, classification in file_specs:
        path = ROOT / rel.replace("/", "\\")
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        write_lines: list[dict[str, Any]] = []
        for idx, line in enumerate(text.splitlines(), start=1):
            if any(p.search(line) for p in WRITE_PATTERNS):
                write_lines.append({"line": idx, "snippet": line.strip()[:160]})
        mutations.append(
            {
                "file": rel,
                "targets": targets,
                "classification": classification,
                "write_operations": len(write_lines),
                "samples": write_lines[:5],
            }
        )

    by_class: dict[str, int] = defaultdict(int)
    for m in mutations:
        by_class[m["classification"]] += 1

    return {
        "schema": "orae-artifact-mutation-audit/v1",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "mutation_path_count": len(mutations),
        "by_classification": dict(by_class),
        "mutation_paths": mutations,
        "active_build_scripts": list(ACTIVE_BUILD_SCRIPTS),
        "note": "Retired V1 writers are archived; stubs at original paths raise InstallerPipelineV1RetiredError.",
    }


def write_v1_retirement_doc(*, dry_run: bool) -> None:
    doc = ARCHIVE / "V1_RETIREMENT.md"
    content = """# Installer Pipeline V1 — Retirement (Phase CLEAN-14)

## Status

**RETIRED** — frozen permanently in `_archive/installer_pipeline_v1/`.

Installer Pipeline V2 will replace this system. V2 is **not implemented** in CLEAN-14.

## What V1 contained

V1 was a multi-layer certification and packaging pipeline:

| Layer | Responsibility |
|-------|----------------|
| Frontend provenance (FPR) | `.orae-frontend-provenance.json`, entry bundle certification |
| Frontend rebaking | `frontend_bake_sync.py` — rebake runtime identity into entry JS |
| Runtime identity | `runtime_identity.json` generation and parity gates |
| Tauri embed certification | TER stamp, embedded frontend cert, embed parity |
| Install manifest | `install_manifest.json` writer and validation |
| Installer sealing | Package layout verification, release metadata embedding |
| Provenance gate | Pre-installer hard gate (`build_provenance_gate.py`) |
| Windows installer | Inno Setup assembly, portable ZIP, C# launcher |
| Package assembly | `build_orae_aevara_package.py`, staging tree mutation |

## Why it was retired

V1 accumulated too many responsibilities in one chain. Certification, rebaking, manifest writing,
sealing, and installer assembly were tightly coupled — making the system hard to reason about and
prone to ordering bugs (e.g. manifest written after FPR certification shifting tree hashes).

CLEAN-13 established repository topology. CLEAN-14 removes V1 from **production authority** so
Pipeline V2 can be built on a clean foundation.

## Active production build chain (post CLEAN-14)

```
scripts/build_wasm_engine.py      → dist/wasm/engine.wasm
scripts/stage_mobile_wasm.py    → AstroApp/assets/wasm/
scripts/build_static_frontend.py → frontend/dist/
scripts/build_tauri_release.py   → dist/desktop-tauri/
```

Supporting modules:
- `release/wasm_sync.py` — certified WASM copy only
- `release/v1_retired.py` — retirement guard

## What was NOT modified

- CALENDAR / COSMOLOGY / calendar.ast
- WASM generation logic (build_wasm_engine.py)
- Tauri runtime source (tauri/src-tauri/src/)
- AstroApp application logic
- Install root / runtime identity **runtime readers** (TS) — only Python **writers** retired

## V2 responsibilities (planned, not implemented)

Installer Pipeline V2 will own:

- Deterministic artifact certification (single pass, no rebaking)
- Install manifest and runtime identity (if still needed)
- Windows/Linux installer assembly
- Provenance gates as explicit pipeline stages with clear inputs/outputs

## Archived paths

- `_archive/installer_pipeline_v1/scripts/` — V1 orchestration scripts
- `_archive/installer_pipeline_v1/release/` — V1 certification modules
- `_archive/installer_pipeline_v1/packaging/windows/` — Inno Setup + C# launcher

Invoking retired scripts or `release.*` stub modules raises `InstallerPipelineV1RetiredError`.
"""
    print(f"{'would write' if dry_run else 'writing'}: {_rel(doc)}")
    if not dry_run:
        doc.write_text(content, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase CLEAN-14 V1 amputation")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    print("Phase CLEAN-14 — quarantining Installer Pipeline V1...")
    moved = quarantine_v1(dry_run=args.dry_run)
    write_v1_retirement_doc(dry_run=args.dry_run)

    mutation_report = audit_artifact_mutations()
    CI_DIR.mkdir(parents=True, exist_ok=True)

    retirement_report = {
        "schema": "orae-v1-retirement-report/v1",
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "dry_run": args.dry_run,
        "archived": moved,
        "active_build_scripts": list(ACTIVE_BUILD_SCRIPTS),
        "production_build_authority_reduced": True,
        "v2_implemented": False,
    }

    paths = {
        "v1_retirement_report": CI_DIR / "v1_retirement_report.json",
        "artifact_mutation_report": CI_DIR / "artifact_mutation_report.json",
        "cleanup_report": CI_DIR / "cleanup_report.json",
    }

    if not args.dry_run:
        paths["v1_retirement_report"].write_text(
            json.dumps(retirement_report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        paths["artifact_mutation_report"].write_text(
            json.dumps(mutation_report, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        cleanup = {
            "schema": "orae-clean-14-cleanup-report/v1",
            "timestamp": retirement_report["timestamp"],
            "phase": "CLEAN-14",
            "archived_counts": {k: len(v) for k, v in moved.items()},
            "active_build_scripts": list(ACTIVE_BUILD_SCRIPTS),
            "reports": {k: _rel(v) for k, v in paths.items()},
        }
        paths["cleanup_report"].write_text(
            json.dumps(cleanup, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    for name, path in paths.items():
        print(f"{name} -> {_rel(path)}")

    print("Phase CLEAN-14 complete.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
