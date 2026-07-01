"""DEV-only structured logging at transport boundaries (Phase 4 observability)."""

from __future__ import annotations

import json
import os
import time
from typing import Any

from engine.engine_version import ENGINE_CONTRACT_VERSION, WASM_ENGINE_SHA256


def is_transport_trace_enabled() -> bool:
    return os.environ.get("ORAE_TRANSPORT_TRACE", "").strip().lower() in ("1", "true", "yes")


def trace_transport_query(
    *,
    transport: str,
    op: str,
    params: dict[str, Any],
    envelope: dict[str, Any],
    dispatch_ms: float | None = None,
    golden_key_hit: bool | None = None,
) -> None:
    """Log transport I/O without changing runtime outputs."""
    if not is_transport_trace_enabled():
        return

    status = envelope.get("status")
    record: dict[str, Any] = {
        "event": "transport_trace",
        "transport": transport,
        "op": op,
        "params": params,
        "status": status,
        "resolved": status == "ok",
        "engine_contract_version": ENGINE_CONTRACT_VERSION,
    }
    if dispatch_ms is not None:
        record["dispatch_ms"] = round(dispatch_ms, 3)
    if golden_key_hit is not None:
        record["golden_key_hit"] = golden_key_hit
    if WASM_ENGINE_SHA256:
        record["wasm_bundle_hash"] = WASM_ENGINE_SHA256
    if status == "error":
        record["error"] = envelope.get("error")
        if envelope.get("error_details"):
            record["error_details"] = envelope["error_details"]

    print(json.dumps(record, sort_keys=True, separators=(",", ":")), flush=True)


class TransportTraceTimer:
    """Context helper for dispatch timing."""

    def __init__(self) -> None:
        self._start = time.perf_counter()
        self.elapsed_ms: float = 0.0

    def stop(self) -> float:
        self.elapsed_ms = (time.perf_counter() - self._start) * 1000.0
        return self.elapsed_ms
