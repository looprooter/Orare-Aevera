#!/usr/bin/env python3
"""
Phase CLEAN-12 — shadow reference detector and truth map builder.

Classifies repository matches into ACTIVE / SHADOW / DEAD / UNKNOWN.
Does not modify source code or CALENDAR/COSMOLOGY trees.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]

# Never scan or classify as deletable
PROTECTED_PREFIXES = (
    "CALENDAR/",
    "CALENDAR\\",
    "COSMOLOGY/",
    "COSMOLOGY\\",
)

CANONICAL_AST_SOURCES = (
    "calendar.ast",
    "fetchAstCalendarAt",
)

CANONICAL_RUNTIME_ANCHORS = (
    "BackendProviderRelease",
    "resolveInstallRoot",
    "validateInstallation",
    "emitBootstrapTrace",
    "install_manifest.json",
    "runtime_identity.json",
    "verifyRuntimeIdentity",
)

SHADOW_SYMBOLS = (
    "findNowDayCell",
    "isCurrentDayCell",
    "highlightMayanAtomicS",
)

DISPLAY_ONLY_ALLOWED = (
    "formatAstDate",
    "isTodayCellByOrdinal",
    "formatPanelHeader",
    "formatUtcDateOnly",
)

SCAN_EXTENSIONS = {
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".py",
    ".rs",
    ".json",
    ".iss",
    ".md",
}

SKIP_DIR_NAMES = {
    ".git",
    ".venv",
    "node_modules",
    "__pycache__",
    ".pytest_cache",
    ".orae_aevara",
    "_archive",
}

DEAD_DIR_NAMES = {
    "dist_build",
    "dist_build_verify",
}

DEAD_GLOB_PATTERNS = (
    "dist/*.log",
    "dist/_*.txt",
    "dist/_*.json",
    "dist/_*.pdb",
    "dist/_proc_macro2_isolate",
)

ARCHIVE_CANDIDATES = (
    "dist/test_install_clean",
    "dist/OraeAevara_staging",
)


@dataclass
class TruthMap:
    active: list[dict[str, Any]] = field(default_factory=list)
    shadow: list[dict[str, Any]] = field(default_factory=list)
    dead: list[dict[str, Any]] = field(default_factory=list)
    unknown: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "active": self.active,
            "shadow": self.shadow,
            "dead": self.dead,
            "unknown": self.unknown,
        }


def _rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _is_protected(path: Path) -> bool:
    rel = _rel(path)
    return any(rel.startswith(p.replace("\\", "/")) for p in PROTECTED_PREFIXES)


def _iter_scan_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        if path.suffix.lower() not in SCAN_EXTENSIONS and path.name not in (
            "OraeAevara.iss",
        ):
            continue
        if _is_protected(path):
            continue
        files.append(path)
    return files


def _read_certified_entry() -> str | None:
    fpr = ROOT / "frontend" / "dist" / ".orae-frontend-provenance.json"
    if not fpr.is_file():
        return None
    data = json.loads(fpr.read_text(encoding="utf-8"))
    return data.get("entry_bundle")


def _read_certified_wasm_sha() -> str | None:
    manifest = ROOT / "frontend" / "dist" / "install_manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        return data.get("wasm_sha256")
    lock = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
    if lock.is_file():
        return json.loads(lock.read_text(encoding="utf-8")).get("wasm_artifact_sha256")
    return None


def _classify_symbol(path: Path, symbol: str, line: str) -> str:
    rel = _rel(path)
    if symbol in SHADOW_SYMBOLS:
        if "frontend_bundle_hygiene" in rel or "runtimeIdentity.ts" in rel:
            return "shadow"
        if "test" in rel.lower() or "audit" in rel.lower():
            return "shadow"
        if symbol in line and "forbidden" in line.lower():
            return "shadow"
        return "unknown"
    if symbol in CANONICAL_AST_SOURCES:
        if rel.startswith("AstroApp/src/"):
            return "active"
        if rel.startswith("release/") or rel.startswith("scripts/"):
            return "active"
        return "shadow"
    if symbol in DISPLAY_ONLY_ALLOWED:
        if "calendarPresentation" in rel or "CalendarDayInspector" in rel:
            return "active"
        return "shadow"
    return "unknown"


def scan_symbol_references(truth: TruthMap) -> None:
    patterns = {
        "findNowDayCell": re.compile(r"findNowDayCell"),
        "isCurrentDayCell": re.compile(r"isCurrentDayCell"),
        "formatAstDate": re.compile(r"formatAstDate"),
        "calendar.ast": re.compile(r"calendar\.ast"),
        "fetchAstCalendarAt": re.compile(r"fetchAstCalendarAt"),
        "resolveInstallRoot": re.compile(r"resolveInstallRoot"),
        "validateInstallation": re.compile(r"validateInstallation"),
        "install_manifest.json": re.compile(r"install_manifest\.json"),
        "runtime_identity.json": re.compile(r"runtime_identity\.json"),
        "orae_engine_wasm": re.compile(r"orae_engine_wasm"),
    }

    for path in _iter_scan_files():
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for symbol, pattern in patterns.items():
            if not pattern.search(text):
                continue
            category = _classify_symbol(path, symbol, text)
            entry = {"path": _rel(path), "symbol": symbol, "category": category}
            bucket = getattr(truth, category if category != "unknown" else "unknown")
            if entry not in bucket:
                bucket.append(entry)


def scan_entry_bundles(truth: TruthMap) -> None:
    certified = _read_certified_entry()
    for path in ROOT.rglob("entry-*.js"):
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        rel = _rel(path)
        name = path.name
        if certified and name == certified:
            truth.active.append({"path": rel, "kind": "entry_bundle", "certified": True})
        elif any(part in DEAD_DIR_NAMES for part in path.parts):
            truth.dead.append({"path": rel, "kind": "entry_bundle", "certified": False})
        elif "test_install_clean" in rel or "Program Files" in rel:
            truth.shadow.append({"path": rel, "kind": "entry_bundle", "certified": False})
        elif rel.startswith("frontend/dist/"):
            if certified and name != certified:
                truth.shadow.append({"path": rel, "kind": "orphan_entry_bundle", "certified": False})
            else:
                truth.active.append({"path": rel, "kind": "entry_bundle", "certified": True})
        else:
            truth.unknown.append({"path": rel, "kind": "entry_bundle"})


def scan_dead_artifacts(truth: TruthMap) -> None:
    for dir_name in DEAD_DIR_NAMES:
        target = ROOT / "frontend" / dir_name
        if target.is_dir():
            truth.dead.append(
                {
                    "path": _rel(target),
                    "kind": "duplicate_frontend_export",
                    "reason": "non-canonical dist_build tree",
                }
            )

    for pattern in DEAD_GLOB_PATTERNS:
        for path in ROOT.glob(pattern):
            if path.is_file():
                truth.dead.append(
                    {"path": _rel(path), "kind": "build_log_artifact", "reason": pattern}
                )

    wasm_sha = _read_certified_wasm_sha()
    for path in ROOT.rglob("orae_engine_wasm*"):
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        rel = _rel(path)
        if path.is_dir():
            truth.unknown.append({"path": rel, "kind": "wasm_artifact_dir"})
            continue
        if wasm_sha and path.suffix == ".wasm":
            try:
                from buildlib.hash_utils import sha256_file

                if sha256_file(path) == wasm_sha:
                    truth.active.append({"path": rel, "kind": "wasm", "certified": True})
                else:
                    truth.dead.append({"path": rel, "kind": "orphan_wasm", "certified": False})
            except Exception:
                truth.unknown.append({"path": rel, "kind": "wasm"})
        else:
            truth.shadow.append({"path": rel, "kind": "wasm_build_artifact"})


def scan_archive_candidates(truth: TruthMap) -> None:
    for rel in ARCHIVE_CANDIDATES:
        path = ROOT / rel.replace("/", "\\") if "\\" not in rel else ROOT / rel
        if not path.exists():
            continue
        truth.shadow.append(
            {
                "path": _rel(path),
                "kind": "non_canonical_install_tree",
                "reason": "archive candidate — not Program Files canonical root",
            }
        )


def scan_canonical_runtime_path(truth: TruthMap) -> None:
    chain = [
        "AstroApp/src/context/BackendProviderRelease.tsx",
        "AstroApp/src/runtime/installRoot.ts",
        "AstroApp/src/runtime/bootstrapTrace.ts",
        "AstroApp/src/runtime/validateInstallation.ts",
        "AstroApp/src/lib/calendarApi.ts",
        "AstroApp/src/platform/runtimeIdentity.ts",
        "AstroApp/src/engine/wasmLoader.ts",
    ]
    for rel in chain:
        path = ROOT / rel.replace("/", "\\")
        if path.is_file():
            truth.active.append({"path": rel, "kind": "canonical_runtime_chain"})


def flag_non_canonical_ast_resolvers(truth: TruthMap) -> None:
    resolver_patterns = (
        "findNowDayCell",
        "isCurrentDayCell",
        "resolveInterval",
        "intervalAst",
        "highlightMayanAtomicS",
    )
    for path in _iter_scan_files():
        if not str(path).replace("\\", "/").startswith("AstroApp/src/"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for sym in resolver_patterns:
            if sym in text and sym not in ("isTodayCellByOrdinal",):
                if sym in SHADOW_SYMBOLS:
                    truth.shadow.append(
                        {
                            "path": _rel(path),
                            "kind": "non_canonical_ast_resolver",
                            "symbol": sym,
                            "note": "suspect until proven dead — do not delete without review",
                        }
                    )


def build_truth_map() -> TruthMap:
    truth = TruthMap()
    scan_canonical_runtime_path(truth)
    scan_symbol_references(truth)
    scan_entry_bundles(truth)
    scan_dead_artifacts(truth)
    scan_archive_candidates(truth)
    flag_non_canonical_ast_resolvers(truth)
    return truth


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase CLEAN-12 shadow reference audit")
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "dist" / "ci" / "truth_map.json",
        help="Write truth map JSON",
    )
    args = parser.parse_args()

    truth = build_truth_map()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(truth.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"truth map -> {args.output.relative_to(ROOT)}")
    print(
        f"  active={len(truth.active)} shadow={len(truth.shadow)} "
        f"dead={len(truth.dead)} unknown={len(truth.unknown)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
