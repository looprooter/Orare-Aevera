#!/usr/bin/env python3
"""Update contract.freeze.lock.json after certified golden/WASM build (dev wrapper)."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from buildlib.contract_freeze import write_freeze_lock

    lock = write_freeze_lock()
    if lock is None:
        print("CONTRACT_FREEZE_UPDATE_FAILED", file=sys.stderr)
        return 1
    print(f"Updated contract freeze lock ({lock['golden_entry_count']} golden entries)")
    print(f"  contract_operations_sha256: {lock['contract_operations_sha256'][:16]}…")
    print(f"  golden_coverage_sha256:     {lock['golden_coverage_sha256'][:16]}…")
    print("CONTRACT_FREEZE_UPDATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
