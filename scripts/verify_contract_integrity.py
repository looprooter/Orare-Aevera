#!/usr/bin/env python3
"""Verify repository state matches contract.freeze.lock.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from scripts.contract_integrity import verify_integrity

    try:
        result = verify_integrity()
    except FileNotFoundError as exc:
        payload = {
            "error": "CONTRACT_INTEGRITY_FAILED",
            "details": [{"field": "contract.freeze.lock.json", "message": str(exc)}],
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    if not result["ok"]:
        payload = {
            "error": "CONTRACT_INTEGRITY_FAILED",
            "details": result["mismatches"],
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        print(
            "Regenerate: poetry run python scripts/build_wasm_engine.py "
            "(updates golden + contract.freeze.lock.json)",
            file=sys.stderr,
        )
        return 1

    print("CONTRACT_INTEGRITY_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
