"""Phase 10.9G — Locked Aevaran temporal state fingerprint and installer binding."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from release.constants import ROOT, read_engine_version_constants
from release.hash_utils import sha256_bytes, sha256_file

AEAVARA_STATE_SCHEMA = "orae-aevara-state/v1"
STATE_SIGNATURE_PREFIX = "ORAE-AEVARA-STATE-SIGNATURE-V1:"
UTC_POLICY_SIGNATURE = "orae_host_utc_unix_ms+engine_time.rs:v1"

LOCK_PATH = ROOT / "contract" / "temporal" / "aevara_state.lock.json"
E2E_VECTORS_PATH = ROOT / "tests" / "engine_contract" / "e2e_temporal_vectors.json"
FREEZE_LOCK_PATH = ROOT / "contract" / "freeze" / "contract.freeze.lock.json"
MOBILE_STATE_PATH = ROOT / "AstroApp" / "assets" / "aevara_state.json"
INSTALLER_STATE_FILENAME = "aevara_state.json"

_FINGERPRINT_EXCLUDE = frozenset(
    {
        "temporal_fingerprint_sha256",
        "contract_verification_signature",
    }
)


def e2e_test_vector_hash() -> str:
    if not E2E_VECTORS_PATH.is_file():
        raise FileNotFoundError(f"missing E2E temporal vectors: {E2E_VECTORS_PATH}")
    return sha256_file(E2E_VECTORS_PATH)


def load_freeze_lock() -> dict[str, Any]:
    if not FREEZE_LOCK_PATH.is_file():
        raise FileNotFoundError(f"missing freeze lock: {FREEZE_LOCK_PATH}")
    return json.loads(FREEZE_LOCK_PATH.read_text(encoding="utf-8"))


def fingerprint_payload(state: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in state.items() if key not in _FINGERPRINT_EXCLUDE}


def canonical_state_bytes(state: dict[str, Any]) -> bytes:
    return json.dumps(fingerprint_payload(state), sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )


def compute_temporal_fingerprint_sha256(state: dict[str, Any]) -> str:
    return sha256_bytes(canonical_state_bytes(state))


def sign_aevara_state(state: dict[str, Any]) -> str:
    digest = sha256_bytes(canonical_state_bytes(state))
    return f"{STATE_SIGNATURE_PREFIX}{digest}"


def verify_aevara_state_signature(state: dict[str, Any]) -> bool:
    signature = state.get("contract_verification_signature")
    if not isinstance(signature, str):
        return False
    return signature.strip() == sign_aevara_state(state)


def build_aevara_state(*, certified_at: str | None = None) -> dict[str, Any]:
    """Build temporal state from certified repository artifacts (post-10.9F)."""
    lock = load_freeze_lock()
    constants = read_engine_version_constants()
    wasm_sha = lock.get("wasm_artifact_sha256") or constants.get("wasm_engine_sha256_registered")
    if not wasm_sha:
        raise RuntimeError("cannot build aevara state without certified wasm_sha256")

    ts = certified_at or datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    state: dict[str, Any] = {
        "schema": AEAVARA_STATE_SCHEMA,
        "wasm_sha256": wasm_sha,
        "contract_hash": lock.get("contract_operations_sha256"),
        "calendar_model_id": constants.get("calendar_artifact_id", "calendar_v1-1-1"),
        "cosmology_version": constants.get("engine_implementation_version", "3.0.0"),
        "artifact_pack_version": constants.get("calendar_artifact_id", "calendar_v1-1-1"),
        "e2e_test_vector_hash": e2e_test_vector_hash(),
        "utc_policy_signature": UTC_POLICY_SIGNATURE,
        "engine_contract_version": constants.get("engine_contract_version", "v1"),
        "certified_at": ts,
    }
    state["temporal_fingerprint_sha256"] = compute_temporal_fingerprint_sha256(state)
    state["contract_verification_signature"] = sign_aevara_state(state)
    return state


def write_aevara_state_lock(*, certified_at: str | None = None) -> dict[str, Any]:
    state = build_aevara_state(certified_at=certified_at)
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOCK_PATH.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    MOBILE_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    MOBILE_STATE_PATH.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return state


def load_aevara_state_lock() -> dict[str, Any]:
    if not LOCK_PATH.is_file():
        raise FileNotFoundError(f"missing aevara state lock: {LOCK_PATH}")
    return json.loads(LOCK_PATH.read_text(encoding="utf-8"))


def verify_aevara_state(state: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if state.get("schema") != AEAVARA_STATE_SCHEMA:
        errors.append(f"schema must be {AEAVARA_STATE_SCHEMA}")

    expected_fp = compute_temporal_fingerprint_sha256(state)
    if state.get("temporal_fingerprint_sha256") != expected_fp:
        errors.append("temporal_fingerprint_sha256 mismatch")

    if not verify_aevara_state_signature(state):
        errors.append("contract_verification_signature invalid")

    if state.get("utc_policy_signature") != UTC_POLICY_SIGNATURE:
        errors.append("utc_policy_signature mismatch")

    live = build_aevara_state(certified_at=state.get("certified_at"))
    for field in (
        "wasm_sha256",
        "contract_hash",
        "calendar_model_id",
        "cosmology_version",
        "artifact_pack_version",
        "e2e_test_vector_hash",
        "engine_contract_version",
    ):
        if state.get(field) != live.get(field):
            errors.append(f"{field} drift: locked={state.get(field)!r} live={live.get(field)!r}")

    return errors


def assert_aevara_state_locked() -> dict[str, Any]:
    """Build-time gate — repository must match locked temporal state."""
    state = load_aevara_state_lock()
    errors = verify_aevara_state(state)
    if errors:
        raise RuntimeError("aevara temporal state lock invalid:\n  " + "\n  ".join(errors))
    return state


def copy_aevara_state_to_release(release_dir: Path) -> Path:
    state = assert_aevara_state_locked()
    dest = release_dir / INSTALLER_STATE_FILENAME
    dest.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return dest
