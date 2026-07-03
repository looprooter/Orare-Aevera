#!/usr/bin/env python3
"""
Parity snapshot — compare Python oracle vs WASM transport vs golden corpus.

Diagnostic only; does not modify runtime behavior.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
GOLDEN_PATH = ROOT / "wasm" / "golden" / "canonical_outputs.json"

# Empty-param ops that bind to live wall clock in Python oracle (skip python vs wasm).
_TIME_VOLATILE_OPS = frozenset(
    {
        "calendar.now",
        "cosmology.live",
        "cosmology.state",
        "calendar.snapshot",
    }
)


def _compare_python_vs_wasm(op: str, params: dict[str, Any]) -> bool:
    if params:
        return True
    return op not in _TIME_VOLATILE_OPS


def _collect_wire_requests() -> list[dict[str, Any]]:
    sys.path.insert(0, str(ROOT))
    from scripts.golden_coverage import (
        collect_derived_requests,
        collect_ui_requests,
        frontend_wire_key,
    )

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    requests: list[dict[str, Any]] = []
    for entry in collect_ui_requests():
        requests.append(
            {
                "id": entry["id"],
                "op": entry["op"],
                "params": dict(entry["params"]),
                "wire_key": frontend_wire_key(entry["op"], entry["params"]),
            }
        )

    now_key = frontend_wire_key("calendar.now", {})
    now_raw = golden.get(now_key)
    if now_raw:
        now_body = json.loads(now_raw)
        if now_body.get("status") == "ok":
            for derived in collect_derived_requests(now_body["result"]):
                requests.append(
                    {
                        "id": derived["id"],
                        "op": derived["op"],
                        "params": dict(derived["params"]),
                        "wire_key": frontend_wire_key(derived["op"], derived["params"]),
                    }
                )
    return requests


def _query_python(op: str, params: dict[str, Any]) -> dict[str, Any]:
    from engine.runtime_interface import ReleaseEngineRuntime

    runtime = ReleaseEngineRuntime()
    return runtime.query({"op": op, "params": params})


def _query_wasm(op: str, params: dict[str, Any]) -> dict[str, Any]:
    from engine.runtime_wasm import WasmEngineRuntime

    runtime = WasmEngineRuntime()
    return runtime.query({"op": op, "params": params})


def _envelope_body(envelope: dict[str, Any]) -> dict[str, Any]:
    from engine.json_serializer import canonicalize_json

    return {
        "status": envelope.get("status"),
        "result": json.loads(canonicalize_json(envelope.get("result"))),
        "metadata": envelope.get("metadata"),
        "error": envelope.get("error"),
        "error_details": envelope.get("error_details"),
    }


def run_snapshot() -> dict[str, Any]:
    os.environ.setdefault("ORACLE_CALENDAR_MODE", "artifact")
    os.environ["ORAE_PRODUCT_RUNTIME"] = "release"

    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    mismatches: list[dict[str, Any]] = []
    unresolved_count = 0
    checked = 0

    for req in _collect_wire_requests():
        op = req["op"]
        params = req["params"]
        wire_key = req["wire_key"]
        checked += 1

        wasm_env = _query_wasm(op, params)
        golden_raw = golden.get(wire_key)
        golden_env = json.loads(golden_raw) if golden_raw else None

        wasm_body = _envelope_body(wasm_env)
        if wasm_env.get("status") != "ok":
            unresolved_count += 1

        if golden_env is None:
            mismatches.append(
                {
                    "id": req["id"],
                    "op": op,
                    "field": "golden_missing",
                    "wire_key": wire_key,
                }
            )
            continue

        golden_body = _envelope_body(golden_env)
        if wasm_body != golden_body:
            mismatches.append(
                {
                    "id": req["id"],
                    "op": op,
                    "field": "wasm_vs_golden",
                    "wire_key": wire_key,
                }
            )

        if not _compare_python_vs_wasm(op, params):
            continue

        python_env = _query_python(op, params)
        python_body = _envelope_body(python_env)
        if python_body != wasm_body:
            mismatches.append(
                {
                    "id": req["id"],
                    "op": op,
                    "field": "python_vs_wasm",
                    "wire_key": wire_key,
                    "note": "deterministic oracle vs WASM replay",
                }
            )

    return {
        "matched": len(mismatches) == 0,
        "mismatches": mismatches,
        "checked": checked,
        "unresolved_count": unresolved_count,
        "timestamp": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
    }


def main() -> int:
    try:
        report = run_snapshot()
    except Exception as exc:  # noqa: BLE001 — CLI boundary
        payload = {
            "error": "PARITY_SNAPSHOT_FAILED",
            "details": [{"message": str(exc)}],
        }
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    if not report["matched"]:
        print("\nPARITY_SNAPSHOT_FAILED", file=sys.stderr)
        return 1

    print("\nPARITY_SNAPSHOT_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
