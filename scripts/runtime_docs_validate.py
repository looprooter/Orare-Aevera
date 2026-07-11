#!/usr/bin/env python3
"""
OBS-3G2-D — Runtime documentation integrity check (documentation only).

Not part of Runtime Certification or build_project.
Does not touch Bundle membership, witnesses, or Runtime implementation.

Emits RUNTIME_DOCS_VALIDATE_OK on success.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME_DOCS = ROOT / "docs" / "runtime"
ARCHIVE_ROOT = ROOT / "docs" / "development" / "archive" / "runtime"
DEV_DOCS = ROOT / "docs" / "development"

TIER0 = [
    RUNTIME_DOCS / "README.md",
    RUNTIME_DOCS / "RUNTIME_1_0_FREEZE.md",
    RUNTIME_DOCS / "RUNTIME_1_0_ARCHITECTURE.md",
    RUNTIME_DOCS / "RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md",
    RUNTIME_DOCS / "runtime_release_certificate.json",
    RUNTIME_DOCS / "runtime_release_certificate.md",
    RUNTIME_DOCS / "RUNTIME_1_0_HISTORY.md",
    RUNTIME_DOCS / "RUNTIME_1_0_DOCUMENTATION_RULES.md",
]

ARCHIVE_MARKERS = [
    ARCHIVE_ROOT / "README.md",
    ARCHIVE_ROOT / "OBS-3G2" / "README.md",
    ARCHIVE_ROOT / "OBS-3" / "README.md",
    ARCHIVE_ROOT / "R-series" / "README.md",
    ARCHIVE_ROOT / "pre-freeze" / "README.md",
]

TIER0_NAMES = {p.name for p in TIER0}

# Docs allowed to mention retired vocabulary (forbidden lists / rules / D-phase provenance).
RETIRED_MENTION_ALLOWLIST = TIER0_NAMES | {
    "OBS_3G2_D_PHASE1_AUDIT.md",
    "OBS_3G2_D_PHASE2_DOCUMENTATION_CONSOLIDATION.md",
    "OBS_3G2_D_PHASE3_RUNTIME_TERMINOLOGY_POLISH.md",
}

# Competing Bundle-law authority outside Tier 0 (Runtime docs scope).
COMPETING_AUTHORITY = [
    re.compile(r"(?i)sole authoritative Runtime reference"),
    re.compile(r"(?i)the authoritative Runtime reference"),
    re.compile(r"(?i)^\*\*Status:\*\*\s*Canonical\b", re.M),
    re.compile(r"(?i)^Status:\s*Canonical\b", re.M),
    re.compile(r"(?i)Canonical Runtime specification\b"),
    re.compile(r"(?i)this is the authoritative Runtime\b"),
    re.compile(r"(?i)RUNTIME_SPECIFICATION\.md is the canonical Runtime"),
]

# Retired vocabulary asserted as current architecture (not negation / forbid lists).
RETIRED_AS_CURRENT = [
    re.compile(r"(?i)(?<!not )(?<!not an )UAEC Runtime\b"),
    re.compile(r"(?i)(?<!not )(?<!Avoid:\s)UAEC architecture\b"),
    re.compile(r"(?i)(?<!not )UAEC execution layer\b"),
    re.compile(r"(?i)(?<!not )UAEC substrate\b"),
    re.compile(r"(?i)(?:must|shall|required to)\s+(?:stage|include|ship|provide)\s+[^\n]{0,40}pyodide\.wasm"),
    re.compile(r"(?i)ensureNodeBundleIndexLayout\s*\([^)]*\)\s*(?:is required|must|should)"),
    re.compile(r"(?i)CDN Runtime\s+(?:is|as)\s+(?:the\s+)?(?:certified|canonical)"),
    re.compile(r"(?i)Metro Runtime host\s+(?:is|as)\s+(?:the\s+)?(?:certified|canonical)"),
    re.compile(r"(?i)dual topology\s+(?:is|as)\s+(?:the\s+)?(?:Runtime|certified|canonical)"),
]


def fail(msg: str, errors: list[str]) -> None:
    errors.append(msg)


def scan_text(text: str, patterns: list[re.Pattern[str]], rel: str, errors: list[str], label: str) -> None:
    for pat in patterns:
        if pat.search(text):
            fail(f"{label} in {rel}: /{pat.pattern}/", errors)


def main() -> int:
    errors: list[str] = []

    print("Authority:")
    for path in TIER0:
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file():
            fail(f"missing Tier 0 / required doc: {rel}", errors)
            print(f"  FAIL  {rel}")
        else:
            print(f"  PASS  {rel}")

    print("Archive:")
    for path in ARCHIVE_MARKERS:
        rel = path.relative_to(ROOT).as_posix()
        if not path.is_file():
            fail(f"missing archive index: {rel}", errors)
            print(f"  FAIL  {rel}")
        else:
            print(f"  PASS  {rel}")

    cert_path = RUNTIME_DOCS / "runtime_release_certificate.json"
    if cert_path.is_file():
        cert = json.loads(cert_path.read_text(encoding="utf-8"))
        if "architecture_vs_instance" not in cert:
            fail("certificate JSON missing architecture_vs_instance", errors)
            print("  FAIL  certificate architecture_vs_instance")
        else:
            print("  PASS  certificate architecture_vs_instance")
        claim = " ".join(cert.get("verification_hints", {}).get("claim_runtime_1_0", []))
        if "NOT required" not in claim:
            fail("certificate verification_hints must state digest match is NOT required", errors)

    print("Terminology:")
    for path in sorted(RUNTIME_DOCS.iterdir()):
        if not path.is_file() or path.suffix not in {".md", ".json"}:
            continue
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        if path.name not in TIER0_NAMES:
            if path.suffix == ".md" and path.name.startswith("RUNTIME_"):
                head = text[:800]
                if "Tier 1" not in head and "Kernel" not in head:
                    fail(f"active non-Tier0 doc lacks Kernel/Tier 1 scope: {path.name}", errors)
            scan_text(text, COMPETING_AUTHORITY, rel, errors, "competing authority")
        if path.name not in RETIRED_MENTION_ALLOWLIST:
            scan_text(text, RETIRED_AS_CURRENT, rel, errors, "retired-as-current")

    # Construction reports must be archived (D-phase reports stay live).
    for path in sorted(DEV_DOCS.glob("OBS_3G2_*.md")):
        if path.name.startswith("OBS_3G2_D_"):
            continue
        fail(
            f"OBS-3G2 construction report still live under docs/development/: {path.name}",
            errors,
        )

    # Live development docs: retired-as-current only (not global "Canonical methodology").
    for path in sorted(DEV_DOCS.glob("*.md")):
        if "archive" in path.parts:
            continue
        if path.name in RETIRED_MENTION_ALLOWLIST or path.name.startswith("OBS_3G2_D_"):
            continue
        rel = path.relative_to(ROOT).as_posix()
        text = path.read_text(encoding="utf-8")
        scan_text(text, RETIRED_AS_CURRENT, rel, errors, "retired-as-current")
        # Only Runtime-specific competing claims in development reports.
        for pat in COMPETING_AUTHORITY:
            if "Canonical" in pat.pattern and "Runtime" not in pat.pattern:
                continue
            if pat.search(text):
                fail(f"competing authority in {rel}: /{pat.pattern}/", errors)

    if errors:
        print("")
        print("RUNTIME_DOCS_VALIDATE_FAIL")
        for err in errors:
            print(f"  x {err}")
        return 1

    print("")
    print("RUNTIME_DOCS_VALIDATE_OK")
    print("  Authority: docs/runtime/README.md")
    print("  Certificate: present")
    print("  History: present")
    print("  Archive: present")
    print("  No retired Runtime terminology (active): PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
