#!/usr/bin/env python3
"""
Static lint: WASM/TS transport layers must not contain engine logic.

Enforcement only — no runtime changes.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

TS_TRANSPORT_FILES = [
    ROOT / "AstroApp/src/engine/devTransport.ts",
    ROOT / "AstroApp/src/engine/wasmMobileRuntime.ts",
    ROOT / "AstroApp/src/engine/wasmEngine.ts",
    ROOT / "AstroApp/src/engine/wasmLoader.ts",
    ROOT / "AstroApp/src/engine/wasmEngineCore.ts",
    ROOT / "AstroApp/src/shared/contractValidator.ts",
]

RUST_TRANSPORT_FILES = [
    ROOT / "wasm/src/lib.rs",
]

# Forbidden engine-logic patterns in transport layers.
TS_FORBIDDEN = [
    (re.compile(r"\bresolveEngineAtomicTime\b"), "time derivation"),
    (re.compile(r"\bresolveCalendarNow\b"), "calendar orchestration"),
    (re.compile(r"\bcalendarProjection\b"), "calendar projection"),
    (re.compile(r"\bnormalizeContractInput\b"), "contract normalization"),
    (re.compile(r"\bcanonicalizeJson\b"), "contract canonicalization"),
    (re.compile(r"\butcMsToMayanAtomicS\b"), "atomic time conversion"),
    (re.compile(r"\bgetSystemAtomicTime\b"), "wall-clock read"),
    (re.compile(r"view_model\.observatory"), "observatory assembly"),
    (re.compile(r"\bbuild_live_output\b"), "cosmology pipeline"),
    (re.compile(r"\bresolve_now\b"), "calendar now assembly"),
]

RUST_FORBIDDEN = [
    (re.compile(r"\bmod contract\b"), "duplicate contract module"),
    (re.compile(r"\bvalidate_operation\b"), "dispatch validation"),
    (re.compile(r"\bnormalize_input\b"), "parameter normalization"),
    (re.compile(r"\bdispatch\s*\("), "dispatch logic"),
    (re.compile(r"\bcompute_state\b"), "cosmology computation"),
    (re.compile(r"\bVSOP\b"), "ephemeris computation"),
    (re.compile(r"\bregistry::"), "duplicate registry dispatch"),
]

# Allowed in contractValidator: parseContractEnvelope, validateContractOutput only.
TS_CONTRACT_VALIDATOR_ALLOWED = {
    "parseContractEnvelope",
    "validateContractOutput",
    "EngineContractEnvelope",
    "ContractValidationError",
}


def lint_file(path: Path, patterns: list[tuple[re.Pattern[str], str]], *, skip_lines: set[int] | None = None) -> list[dict[str, str]]:
    if not path.is_file():
        return [{"file": str(path.relative_to(ROOT)), "line": "0", "rule": "missing file"}]
    violations: list[dict[str, str]] = []
    text = path.read_text(encoding="utf-8")
    for line_no, line in enumerate(text.splitlines(), start=1):
        if skip_lines and line_no in skip_lines:
            continue
        for pattern, rule in patterns:
            if pattern.search(line):
                violations.append(
                    {
                        "file": str(path.relative_to(ROOT)),
                        "line": str(line_no),
                        "rule": rule,
                        "snippet": line.strip()[:120],
                    }
                )
    return violations


def main() -> int:
    violations: list[dict[str, str]] = []

    for path in TS_TRANSPORT_FILES:
        patterns = TS_FORBIDDEN
        if path.name == "contractValidator.ts":
            # File must not define normalization helpers.
            extra = lint_file(path, patterns)
            for v in extra:
                if "normalizeContractInput" in v.get("snippet", "") or "canonicalizeJson" in v.get("snippet", ""):
                    violations.append(v)
            continue
        violations.extend(lint_file(path, patterns))

    for path in RUST_TRANSPORT_FILES:
        violations.extend(lint_file(path, RUST_FORBIDDEN))

    # contract/ directory must not exist under wasm/src
    contract_dir = ROOT / "wasm/src/contract"
    if contract_dir.is_dir():
        violations.append(
            {
                "file": str(contract_dir.relative_to(ROOT)),
                "line": "0",
                "rule": "duplicate contract module directory",
                "snippet": "wasm/src/contract must not exist",
            }
        )

    if violations:
        payload = {
            "error": "WASM_TRANSPORT_LINT_FAILED",
            "details": violations,
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    print("WASM_TRANSPORT_LINT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
