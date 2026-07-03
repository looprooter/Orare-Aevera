#!/usr/bin/env python3
"""Contract freeze integrity — dev wrapper around buildlib.contract_freeze."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from buildlib.contract_freeze import (  # noqa: E402
    FREEZE_LOCK_PATH,
    SCHEMA,
    e2e_temporal_vectors_hash,
    temporal_fingerprint_sha256,
    verify_integrity,
    write_freeze_lock,
)

__all__ = [
    "FREEZE_LOCK_PATH",
    "SCHEMA",
    "e2e_temporal_vectors_hash",
    "temporal_fingerprint_sha256",
    "verify_integrity",
    "write_freeze_lock",
]


def main() -> int:
    result = verify_integrity()
    if result["ok"]:
        print("CONTRACT_INTEGRITY_OK")
        return 0
    print("CONTRACT_INTEGRITY_FAILED", file=sys.stderr)
    for item in result["mismatches"]:
        print(f"  x {item['field']}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
