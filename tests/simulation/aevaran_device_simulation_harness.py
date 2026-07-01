#!/usr/bin/env python3
"""
Cross-platform device simulation harness — Phase 8.

All platforms are simulated via the same certified WASM artifact.
Identical inputs must yield identical envelope hashes.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
VECTORS_PATH = ROOT / "tests" / "simulation" / "device_test_vectors.json"
WASM_PATH = ROOT / "dist" / "wasm" / "engine.wasm"

PLATFORMS = ("ios", "android", "desktop", "web")


def _canonical_hash(envelope: dict[str, Any]) -> str:
    payload = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _wire_key(op: str, params: dict[str, Any]) -> str:
    sys.path.insert(0, str(ROOT))
    from scripts.golden_coverage import frontend_wire_key

    return frontend_wire_key(op, params)


def _query_wasm(op: str, params: dict[str, Any]) -> dict[str, Any]:
    sys.path.insert(0, str(ROOT))
    from engine.wasm_bridge import wasm_call_engine

    raw = wasm_call_engine(json.dumps({"op": op, "params": params}, separators=(",", ":")))
    return json.loads(raw)


def run_simulation(
    *,
    release_version: str | None = None,
    platforms: list[str] | None = None,
) -> dict[str, Any]:
    vectors_doc = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    release = release_version or vectors_doc.get("release_version", "1.0.0")
    platform_list = platforms or list(vectors_doc.get("platforms", PLATFORMS))
    vectors = vectors_doc["test_vectors"]

    mismatches: list[dict[str, Any]] = []
    results: list[dict[str, Any]] = []

    for vector in vectors:
        op = vector["op"]
        params = dict(vector.get("params") or {})
        vid = vector["id"]

        reference_hash: str | None = None
        reference_status: str | None = None
        per_platform: dict[str, str] = {}

        for platform in platform_list:
            envelope = _query_wasm(op, params)
            env_hash = _canonical_hash(envelope)
            per_platform[platform] = env_hash

            if reference_hash is None:
                reference_hash = env_hash
                reference_status = envelope.get("status")
            elif env_hash != reference_hash:
                mismatches.append(
                    {
                        "id": vid,
                        "op": op,
                        "platform": platform,
                        "expected_hash": reference_hash,
                        "actual_hash": env_hash,
                    }
                )

        results.append(
            {
                "id": vid,
                "op": op,
                "params": params,
                "wire_key": _wire_key(op, params),
                "status": reference_status,
                "envelope_hash": reference_hash,
                "platforms": per_platform,
            }
        )

    return {
        "matched": len(mismatches) == 0,
        "release_version": release,
        "platforms": platform_list,
        "vector_count": len(vectors),
        "mismatches": mismatches,
        "results": results,
    }


def main() -> int:
    try:
        report = run_simulation()
    except Exception as exc:  # noqa: BLE001 — harness boundary
        payload = {"error": "DEVICE_SIMULATION_FAILED", "details": [{"message": str(exc)}]}
        print(json.dumps(payload, indent=2), file=sys.stderr)
        return 1

    print(json.dumps(report, indent=2))
    if not report["matched"]:
        print("\nDEVICE_SIMULATION_FAILED", file=sys.stderr)
        return 1

    print("\nDEVICE_SIMULATION_OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
