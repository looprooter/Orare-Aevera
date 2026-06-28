"""Engine Contract v1 — request parsing and response envelope."""

from __future__ import annotations

import json
from typing import Any

from engine.engine_version import (
    CERTIFIED_ARTIFACT_ID,
    CONTRACT_OPERATIONS,
    CALENDAR_OPERATIONS,
    ENGINE_CONTRACT_VERSION,
    ENGINE_IMPLEMENTATION_VERSION,
    _VOLATILE_RESULT_KEYS,
)

_OPERATION_ALIASES: dict[str, str] = {
    "state.query": "cosmology.state",
}


def parse_contract_input(raw: str) -> dict[str, Any]:
    """
    Parse Engine Contract v1 input or legacy bridge format.

    Contract v1::
        {"operation": "cosmology.live", "timestamp": 631152000.0, "context": {}}

    Legacy bridge (Phase 25)::
        {"op": "cosmology.live", "params": {"t": 631152000.0}}
    """
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("input must be a JSON object")

    if "operation" in data:
        operation = data["operation"]
        if not isinstance(operation, str) or not operation.strip():
            raise ValueError("operation must be a non-empty string")
        operation = _OPERATION_ALIASES.get(operation, operation)
        if operation not in CONTRACT_OPERATIONS:
            raise ValueError(f"unknown operation: {operation}")
        context = data.get("context") or {}
        if not isinstance(context, dict):
            raise ValueError("context must be an object")
        params = dict(context)
        if data.get("timestamp") is not None:
            params["t"] = data["timestamp"]
        return {"op": operation, "params": params}

    op = data.get("op")
    if not op or not isinstance(op, str):
        raise ValueError("missing string field: operation or op")
    op = _OPERATION_ALIASES.get(op, op)
    params = data.get("params") or {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")
    return {"op": op, "params": params}


def normalize_contract_result(result: Any) -> Any:
    """
    Strip non-deterministic reference-engine metadata before contract envelope.

    Does not modify COSMOLOGY/CALENDAR — only shapes the contract output.
    """
    if isinstance(result, dict):
        return {
            key: normalize_contract_result(value)
            for key, value in result.items()
            if key not in _VOLATILE_RESULT_KEYS
        }
    if isinstance(result, list):
        return [normalize_contract_result(item) for item in result]
    return result


def build_metadata(*, operation: str) -> dict[str, Any]:
    meta: dict[str, Any] = {
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
        "engine_version": ENGINE_IMPLEMENTATION_VERSION,
        "deterministic_flag": True,
    }
    if operation.startswith("calendar") or operation in CALENDAR_OPERATIONS:
        meta["artifact_version"] = CERTIFIED_ARTIFACT_ID
    return meta


def success_response(*, operation: str, result: Any) -> dict[str, Any]:
    normalized = normalize_contract_result(result)
    envelope = {
        "status": "ok",
        "result": normalized,
        "metadata": build_metadata(operation=operation),
        "ok": True,
    }
    return envelope


def error_response(*, operation: str | None, message: str) -> dict[str, Any]:
    op = operation or "unknown"
    envelope = {
        "status": "error",
        "result": {},
        "metadata": build_metadata(operation=op),
        "ok": False,
        "error": message,
    }
    return envelope
