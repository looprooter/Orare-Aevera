"""
WASM engine runtime (Phase 25.C3 bridge / Phase 25.C4 execution).

Stateless adapter that validates contract I/O and delegates execution to the
compiled WASM module via ``engine.wasm_bridge.wasm_call_engine``.

Does NOT import COSMOLOGY or CALENDAR — execution is exclusively via WASM.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from engine.contract_v1 import parse_contract_input
from engine.engine_version import CONTRACT_OPERATIONS, ENGINE_CONTRACT_VERSION
from engine.entrypoint_guard import assert_wasm_engine_purity
from engine.json_serializer import canonicalize_json
from engine.runtime_interface import EngineRuntime
from engine.wasm_bridge import WASM_ARTIFACT_MISSING, WasmEngineError, wasm_call_engine
from engine.wasm_determinism import assert_wasm_determinism

_CONTRACT_PATH = Path(__file__).resolve().parent / "wasm_entry_contract.json"
_contract_cache: dict[str, Any] | None = None


def load_wasm_entry_contract() -> dict[str, Any]:
    """Load frozen WASM entry contract specification."""
    global _contract_cache
    if _contract_cache is None:
        _contract_cache = json.loads(_CONTRACT_PATH.read_text(encoding="utf-8"))
    return _contract_cache


def validate_wasm_input(input_json: dict[str, Any]) -> dict[str, Any]:
    """
    Validate normalized engine input against ``wasm_entry_contract.json``.

    Accepts ``{op, params}`` (post-``parse_contract_input``) or raw contract fields.
    """
    contract = load_wasm_entry_contract()
    allowed_ops = set(contract.get("input", {}).get("operation", {}).get("enum", []))
    allowed_ops.update(CONTRACT_OPERATIONS)

    if "operation" in input_json:
        raw = json.dumps(input_json)
        normalized = parse_contract_input(raw)
    elif "op" in input_json:
        normalized = {
            "op": input_json["op"],
            "params": input_json.get("params") or {},
        }
    else:
        raise ValueError("WASM input must include operation or op")

    op = normalized["op"]
    if op not in allowed_ops:
        raise ValueError(f"WASM contract: unknown operation {op!r}")

    params = normalized.get("params") or {}
    if not isinstance(params, dict):
        raise ValueError("WASM contract: params must be an object")

    return normalized


def validate_wasm_output(output_json: dict[str, Any]) -> None:
    """Validate output envelope against WASM entry contract schema."""
    contract = load_wasm_entry_contract()
    required_top = contract.get("output", {}).get("required", ["status", "result", "metadata"])
    for key in required_top:
        if key not in output_json:
            raise ValueError(f"WASM contract output missing required field: {key}")

    status = output_json["status"]
    if status not in ("ok", "error"):
        raise ValueError(f"WASM contract output invalid status: {status!r}")

    metadata = output_json["metadata"]
    if not isinstance(metadata, dict):
        raise ValueError("WASM contract output metadata must be an object")

    meta_required = contract.get("output", {}).get("metadata", {}).get(
        "required", ["engine_contract_version", "deterministic_flag"]
    )
    for key in meta_required:
        if key not in metadata:
            raise ValueError(f"WASM contract output metadata missing: {key}")

    if metadata.get("engine_contract_version") != ENGINE_CONTRACT_VERSION:
        raise ValueError("WASM contract output engine_contract_version mismatch")

    if metadata.get("deterministic_flag") is not True:
        raise ValueError("WASM contract output deterministic_flag must be true")


def parity_test_hook(
    *,
    python_output: dict[str, Any],
    wasm_output: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Cross-runtime parity report (Phase C4)."""
    validate_wasm_output(python_output)
    report: dict[str, Any] = {
        "phase": "C4",
        "python_structure_valid": True,
        "wasm_structure_valid": False,
        "execution_parity": False,
    }
    if wasm_output is not None:
        validate_wasm_output(wasm_output)
        report["wasm_structure_valid"] = True
        report["status_match"] = python_output.get("status") == wasm_output.get("status")
        report["metadata_match"] = python_output.get("metadata") == wasm_output.get(
            "metadata"
        )
        report["result_match"] = canonicalize_json(python_output.get("result")) == canonicalize_json(
            wasm_output.get("result")
        )
        report["execution_parity"] = (
            report["status_match"]
            and report["metadata_match"]
            and report["result_match"]
        )
    return report


class WasmEngineRuntime(EngineRuntime):
    """
    WASM production runtime adapter (Phase 25.C4 / 26B).

    Validates contract I/O, enforces determinism guards, executes compiled WASM.
    No Python engine fallback is permitted in production modes.
    """

    def __init__(self, *, mode: str = "wasm") -> None:
        if mode not in ("wasm", "release"):
            raise ValueError(f"WasmEngineRuntime mode must be wasm or release, got {mode!r}")
        self._mode = mode

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def transport_path(self) -> str:
        return "wasm"

    def query(self, input_json: dict[str, Any]) -> dict[str, Any]:
        from engine.transport_trace import TransportTraceTimer, trace_transport_query

        assert_wasm_engine_purity()
        assert_wasm_determinism()
        validated = validate_wasm_input(input_json)
        canonical_in = canonicalize_json(validated)
        op = validated["op"]
        params = validated.get("params") or {}
        timer = TransportTraceTimer()
        try:
            canonical_out = wasm_call_engine(canonical_in)
            output = json.loads(canonical_out)
            validate_wasm_output(output)
            golden_hit = output.get("status") == "ok"
            trace_transport_query(
                transport="wasm",
                op=op,
                params=params,
                envelope=output,
                dispatch_ms=timer.stop(),
                golden_key_hit=golden_hit,
            )
            return output
        except WasmEngineError as exc:
            if WASM_ARTIFACT_MISSING in str(exc):
                raise RuntimeError(WASM_ARTIFACT_MISSING) from exc
            raise
