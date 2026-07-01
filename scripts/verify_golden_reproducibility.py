#!/usr/bin/env python3
"""
Verify golden corpus integrity — hash-locked and coverage-complete.

Does not regenerate live oracle output (calendar.now drifts with wall clock).
Integrity is enforced via contract.freeze.lock.json + UI coverage manifest.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = ROOT / "wasm" / "golden" / "canonical_outputs.json"


def verify_reproducibility() -> dict[str, object]:
    sys.path.insert(0, str(ROOT))
    from scripts.contract_integrity import golden_coverage_hash, load_freeze_lock
    from scripts.golden_coverage import verify_golden_coverage

    if not GOLDEN_PATH.is_file():
        return {"ok": False, "error": "missing golden file", "path": str(GOLDEN_PATH)}

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    coverage = verify_golden_coverage(golden)
    lock = load_freeze_lock()
    current_hash = golden_coverage_hash()
    locked_hash = lock.get("golden_coverage_sha256")

    details: list[dict[str, object]] = []
    if current_hash != locked_hash:
        details.append(
            {
                "field": "golden_coverage_sha256",
                "locked": locked_hash,
                "current": current_hash,
            }
        )
    if not coverage["complete"]:
        details.append({"field": "coverage", "missing": coverage["missing"]})
    if lock.get("golden_entry_count") != len(golden):
        details.append(
            {
                "field": "golden_entry_count",
                "locked": lock.get("golden_entry_count"),
                "current": len(golden),
            }
        )

    return {
        "ok": len(details) == 0,
        "golden_coverage_sha256": current_hash,
        "golden_entry_count": len(golden),
        "ui_coverage_complete": coverage["complete"],
        "details": details,
    }


def main() -> int:
    result = verify_reproducibility()
    if not result["ok"]:
        payload = {
            "error": "GOLDEN_REPRODUCIBILITY_FAILED",
            "details": result,
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        print(
            "Regenerate: poetry run python scripts/build_wasm_engine.py",
            file=sys.stderr,
        )
        return 1

    print("GOLDEN_REPRODUCIBILITY_OK")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
