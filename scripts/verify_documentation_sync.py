#!/usr/bin/env python3
"""Phase 26D.3 — documentation synchronization audit."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Files scanned for legacy production terminology
DOC_PATHS = (
    ROOT / "README.md",
    ROOT / "README_FIRST_RUN.md",
    ROOT / "tauri" / "README_TAURI.md",
    ROOT / "mobile" / "README.md",
    ROOT / "docs" / "ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md",
)

DOCS_GLOB = "docs/*.md"

HISTORY_FILE = ROOT / "docs" / "ARCHITECTURE_HISTORY.md"

# Historical phase reports — preserved as audit records, not current-facing docs
PHASE_DOC_PATTERN = re.compile(r"ORAE_AEVARA_PHASE\d+", re.I)

# Non-primary docs that remain current-facing when using --all-docs
CURRENT_DOCS_EXTRA = (
    "ORAE_AEVARA_BUILD_PIPELINE.md",
    "ORAE_AEVARA_v1_0_1_RELEASE.md",
)

# Patterns that must not appear in current-facing docs (allowed in ARCHITECTURE_HISTORY.md)
FORBIDDEN_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("loopback_port", re.compile(r"127\.0\.0\.1:8000", re.I)),
    ("localhost", re.compile(r"\blocalhost\b", re.I)),
    ("deprecated_release_script", re.compile(r"build_orae_aevara_release\.py", re.I)),
    ("deprecated_runtime_manifest", re.compile(r"runtime_manifest\.json", re.I)),
    (
        "api_server_production",
        re.compile(r"api\.server.*production|production.*api\.server", re.I),
    ),
    (
        "engine_query_production",
        re.compile(
            r"(production|release|end-user|end user).{0,80}python\s+-m\s+engine\.query|"
            r"python\s+-m\s+engine\.query.{0,80}(production|release|end-user|end user)",
            re.I | re.DOTALL,
        ),
    ),
)

# Required version strings in primary docs
REQUIRED_VERSION_MARKERS = (
    ("product_release", re.compile(r"1\.0\.1")),
    ("engine_contract", re.compile(r'\bv1\b|engine contract.*v1', re.I)),
    ("wasm_engine", re.compile(r"1\.0\.0")),
    ("calendar_artifact", re.compile(r"calendar_v1-1-1")),
)

REQUIRED_CURRENT_ARCHITECTURE_MARKERS = (
    re.compile(r"engine\.wasm", re.I),
    re.compile(r"Engine Contract v1|engine contract.*v1", re.I),
    re.compile(r"build_release_all\.py"),
    re.compile(r"verify_release_offline_seal\.py"),
    re.compile(r"ci_release_gate\.py"),
)


def _is_historical_doc(path: Path) -> bool:
    if path.resolve() == HISTORY_FILE.resolve():
        return True
    return bool(PHASE_DOC_PATTERN.search(path.name))


def _collect_doc_files(*, include_all_docs: bool) -> list[Path]:
    files: list[Path] = []
    for path in DOC_PATHS:
        if path.is_file() and not _is_historical_doc(path):
            files.append(path)
    if include_all_docs:
        for name in CURRENT_DOCS_EXTRA:
            path = ROOT / "docs" / name
            if path.is_file() and path not in files:
                files.append(path)
    return files


def audit_documentation(*, include_all_docs: bool = False) -> list[str]:
    errors: list[str] = []

    readme = ROOT / "README.md"
    if readme.is_file():
        text = readme.read_text(encoding="utf-8")
        for label, pattern in REQUIRED_VERSION_MARKERS:
            if not pattern.search(text):
                errors.append(f"README.md: missing version marker ({label})")
        for pattern in REQUIRED_CURRENT_ARCHITECTURE_MARKERS:
            if not pattern.search(text):
                errors.append(f"README.md: missing current architecture marker ({pattern.pattern})")

    for path in _collect_doc_files(include_all_docs=include_all_docs):
        if _is_historical_doc(path):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            errors.append(f"{path.relative_to(ROOT)}: cannot read ({exc})")
            continue

        for label, pattern in FORBIDDEN_PATTERNS:
            if pattern.search(text):
                errors.append(
                    f"{path.relative_to(ROOT)}: forbidden legacy pattern [{label}] "
                    f"(move to docs/ARCHITECTURE_HISTORY.md if historical)"
                )

    if not HISTORY_FILE.is_file():
        errors.append("docs/ARCHITECTURE_HISTORY.md: missing (required deprecation archive)")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit documentation synchronization (Phase 26D.3)")
    parser.add_argument(
        "--all-docs",
        action="store_true",
        help="Scan all docs/*.md (excluding ARCHITECTURE_HISTORY.md)",
    )
    args = parser.parse_args()

    errors = audit_documentation(include_all_docs=args.all_docs)
    if errors:
        print("VERIFY_DOCUMENTATION_SYNC: FAIL\n", file=sys.stderr)
        for err in errors:
            print(f"  x {err}", file=sys.stderr)
        return 1

    print("VERIFY_DOCUMENTATION_SYNC: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
