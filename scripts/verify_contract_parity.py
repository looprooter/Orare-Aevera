#!/usr/bin/env python3
"""Verify WASM golden coverage matches UI contract surface (engine authority)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.path.insert(0, str(ROOT))
    from engine.engine_version import CONTRACT_OPERATIONS
    from scripts.golden_coverage import (
        build_contract_surface_manifest,
        load_ui_coverage,
        verify_golden_coverage,
    )

    golden_path = ROOT / "wasm" / "golden" / "canonical_outputs.json"
    if not golden_path.is_file():
        payload = {
            "error": "CONTRACT_PARITY_FAILED",
            "details": [{"field": "golden", "message": f"missing {golden_path}"}],
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    golden = json.loads(golden_path.read_text(encoding="utf-8"))
    result = verify_golden_coverage(golden)
    manifest = build_contract_surface_manifest()
    ui = load_ui_coverage()

    details: list[dict[str, object]] = []

    # Every UI op must be registered in engine CONTRACT_OPERATIONS.
    ui_ops = set(manifest["ui_required_ops"])
    unknown_ops = sorted(op for op in ui_ops if op not in CONTRACT_OPERATIONS)
    if unknown_ops:
        details.append(
            {
                "field": "ui_ops_not_in_contract",
                "ops": unknown_ops,
                "message": "UI manifest ops must be subset of CONTRACT_OPERATIONS",
            }
        )

    # Static UI manifest entries must declare ops in CONTRACT_OPERATIONS.
    for entry in ui.get("static_requests", []):
        op = entry["op"]
        if op not in CONTRACT_OPERATIONS:
            details.append(
                {
                    "field": "static_request",
                    "id": entry["id"],
                    "op": op,
                    "message": "not in CONTRACT_OPERATIONS",
                }
            )

    for entry in ui.get("derived_from_calendar_now", []):
        op = entry["op"]
        if op not in CONTRACT_OPERATIONS:
            details.append(
                {
                    "field": "derived_request",
                    "id": entry["id"],
                    "op": op,
                    "message": "not in CONTRACT_OPERATIONS",
                }
            )

    if result["missing"]:
        for item in result["missing"]:
            details.append(
                {
                    "field": "golden_coverage",
                    "id": item["id"],
                    "op": item["op"],
                    "wire_key": item.get("wire_key"),
                    "message": "no golden entry for UI wire request",
                }
            )

    print("Contract surface manifest ops:", len(manifest["contract_operations"]))
    print("UI required ops:", len(result["ui_required_ops"]))
    print("Golden entries:", result["golden_entry_count"])

    if details:
        payload = {"error": "CONTRACT_PARITY_FAILED", "details": details}
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    print("CONTRACT_PARITY_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
