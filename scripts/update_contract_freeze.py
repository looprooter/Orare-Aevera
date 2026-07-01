#!/usr/bin/env python3
"""Update contract.freeze.lock.json after certified golden/WASM build."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.contract_integrity import write_freeze_lock

    lock = write_freeze_lock()
    print(f"Updated contract freeze lock ({lock['golden_entry_count']} golden entries)")
    print(f"  contract_operations_sha256: {lock['contract_operations_sha256'][:16]}…")
    print(f"  golden_coverage_sha256:     {lock['golden_coverage_sha256'][:16]}…")
    print("CONTRACT_FREEZE_UPDATED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
