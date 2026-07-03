#!/usr/bin/env python3
"""Contract freeze integrity — hash computation and verification (engine authority only)."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
FREEZE_LOCK_PATH = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
AEAVARA_STATE_LOCK_PATH = ROOT / "contract" / "temporal" / "aevara_state.lock.json"
E2E_VECTORS_PATH = ROOT / "tests" / "engine_contract" / "e2e_temporal_vectors.json"
GOLDEN_PATH = ROOT / "wasm" / "golden" / "canonical_outputs.json"
UI_COVERAGE_PATH = ROOT / "tests" / "engine_contract" / "ui_coverage.json"
WASM_DIST_PATH = ROOT / "dist" / "wasm" / "engine.wasm"
SCHEMA = "orae-contract-freeze/v1"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def e2e_temporal_vectors_hash() -> str:
    if not E2E_VECTORS_PATH.is_file():
        raise FileNotFoundError(f"missing E2E temporal vectors: {E2E_VECTORS_PATH}")
    return sha256_file(E2E_VECTORS_PATH)


def temporal_fingerprint_sha256() -> str | None:
    if not AEAVARA_STATE_LOCK_PATH.is_file():
        return None
    lock = json.loads(AEAVARA_STATE_LOCK_PATH.read_text(encoding="utf-8"))
    return lock.get("temporal_fingerprint_sha256")


def contract_operations_hash() -> str:
    from engine.engine_version import CONTRACT_OPERATIONS

    payload = json.dumps(sorted(CONTRACT_OPERATIONS), separators=(",", ":")).encode("utf-8")
    return sha256_bytes(payload)


def ui_coverage_hash() -> str:
    return sha256_file(UI_COVERAGE_PATH)


def golden_coverage_hash() -> str:
    return sha256_file(GOLDEN_PATH)


def wasm_artifact_hash() -> str | None:
    if not WASM_DIST_PATH.is_file():
        return None
    return sha256_file(WASM_DIST_PATH)


def engine_contract_version() -> str:
    from engine.engine_version import ENGINE_CONTRACT_VERSION

    return ENGINE_CONTRACT_VERSION


def compute_integrity_snapshot(*, certified_at: str | None = None) -> dict[str, Any]:
    """Recompute all integrity fields from repository state."""
    ts = certified_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    wasm_hash = wasm_artifact_hash()
    from engine.engine_version import CONTRACT_OPERATIONS, WASM_ENGINE_SHA256

    registered_wasm_hash = wasm_hash or WASM_ENGINE_SHA256
    temporal_fp = temporal_fingerprint_sha256()

    snapshot: dict[str, Any] = {
        "schema": SCHEMA,
        "engine_contract_version": engine_contract_version(),
        "contract_operations": sorted(CONTRACT_OPERATIONS),
        "contract_operations_sha256": contract_operations_hash(),
        "ui_coverage_sha256": ui_coverage_hash(),
        "golden_coverage_sha256": golden_coverage_hash(),
        "wasm_golden_bundle_sha256": golden_coverage_hash(),
        "wasm_artifact_sha256": wasm_hash,
        "engine_version_wasm_sha256": registered_wasm_hash,
        "e2e_temporal_vectors_sha256": e2e_temporal_vectors_hash(),
        "golden_entry_count": len(json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))),
        "certified_at": ts,
    }
    if temporal_fp:
        snapshot["temporal_fingerprint_sha256"] = temporal_fp
    return snapshot


def load_freeze_lock() -> dict[str, Any]:
    if not FREEZE_LOCK_PATH.is_file():
        raise FileNotFoundError(f"missing contract freeze lock: {FREEZE_LOCK_PATH}")
    return json.loads(FREEZE_LOCK_PATH.read_text(encoding="utf-8"))


def write_freeze_lock(*, certified_at: str | None = None) -> dict[str, Any]:
    """Write contract.freeze.lock.json (run after certified WASM/golden build)."""
    lock = compute_integrity_snapshot(certified_at=certified_at)
    FREEZE_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    FREEZE_LOCK_PATH.write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    return lock


def verify_integrity() -> dict[str, Any]:
    """Compare live repository state against contract.freeze.lock.json."""
    lock = load_freeze_lock()
    live = compute_integrity_snapshot(certified_at=lock.get("certified_at"))

    fields = [
        "engine_contract_version",
        "contract_operations_sha256",
        "ui_coverage_sha256",
        "golden_coverage_sha256",
        "wasm_golden_bundle_sha256",
        "e2e_temporal_vectors_sha256",
    ]

    mismatches: list[dict[str, str]] = []
    for field in fields:
        locked = lock.get(field)
        current = live.get(field)
        if locked != current:
            mismatches.append(
                {
                    "field": field,
                    "locked": str(locked),
                    "current": str(current),
                }
            )

    if live.get("wasm_artifact_sha256") and lock.get("wasm_artifact_sha256"):
        if lock["wasm_artifact_sha256"] != live["wasm_artifact_sha256"]:
            mismatches.append(
                {
                    "field": "wasm_artifact_sha256",
                    "locked": str(lock["wasm_artifact_sha256"]),
                    "current": str(live["wasm_artifact_sha256"]),
                }
            )

    if lock.get("temporal_fingerprint_sha256") and live.get("temporal_fingerprint_sha256"):
        if lock["temporal_fingerprint_sha256"] != live["temporal_fingerprint_sha256"]:
            mismatches.append(
                {
                    "field": "temporal_fingerprint_sha256",
                    "locked": str(lock["temporal_fingerprint_sha256"]),
                    "current": str(live["temporal_fingerprint_sha256"]),
                }
            )

    from engine.engine_version import WASM_ENGINE_SHA256

    if WASM_ENGINE_SHA256 and lock.get("engine_version_wasm_sha256"):
        if lock["engine_version_wasm_sha256"] != WASM_ENGINE_SHA256:
            mismatches.append(
                {
                    "field": "engine_version_wasm_sha256",
                    "locked": str(lock["engine_version_wasm_sha256"]),
                    "current": str(WASM_ENGINE_SHA256),
                }
            )

    locked_ops = set(lock.get("contract_operations") or [])
    live_ops = set(live.get("contract_operations") or [])
    if locked_ops != live_ops:
        mismatches.append(
            {
                "field": "contract_operations",
                "locked": str(sorted(locked_ops)),
                "current": str(sorted(live_ops)),
            }
        )

    return {
        "ok": len(mismatches) == 0,
        "mismatches": mismatches,
        "lock": lock,
        "live": live,
    }
