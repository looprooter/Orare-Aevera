"""Contract observability helpers — enrich error envelopes without changing resolution."""

from __future__ import annotations

from typing import Any

UNRESOLVED_CONTRACT_STATE = "UNRESOLVED_CONTRACT_STATE"


def unresolved_error_details(
    *,
    op: str,
    params: dict[str, Any],
    reason_code: str = "golden_key_miss",
    missing_fields: list[str] | None = None,
    wire_key: str | None = None,
) -> dict[str, Any]:
    """Structured UNRESOLVED metadata (observability only — no inference)."""
    details: dict[str, Any] = {
        "op": op,
        "params": params,
        "reason_code": reason_code,
        "missing_fields": missing_fields or [],
    }
    if wire_key is not None:
        details["wire_key"] = wire_key
    return details


def enrich_unresolved_envelope(
    envelope: dict[str, Any],
    *,
    op: str,
    params: dict[str, Any],
    reason_code: str = "golden_key_miss",
    wire_key: str | None = None,
) -> dict[str, Any]:
    """Attach error_details to an existing UNRESOLVED envelope."""
    if envelope.get("error") != UNRESOLVED_CONTRACT_STATE:
        return envelope
    enriched = dict(envelope)
    enriched["error_details"] = unresolved_error_details(
        op=op,
        params=params,
        reason_code=reason_code,
        wire_key=wire_key,
    )
    return enriched
