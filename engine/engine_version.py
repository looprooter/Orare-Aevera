"""Engine contract and implementation version registry (Option C / Contract v1)."""

from __future__ import annotations

ENGINE_CONTRACT_VERSION = "v1"
ENGINE_IMPLEMENTATION_VERSION = "3.0.0"
CERTIFIED_ARTIFACT_ID = "calendar_v1-1-1"

WASM_ENGINE_VERSION = "1.0.0"
WASM_ENGINE_SHA256: str | None = "0c2a176766235fe2b620d2defff4ff02f4beb7b11597b8f43c56c65f989eac81"

PRODUCT_RELEASE_VERSION = "1.0.1"
RELEASE_FROZEN = True

# Keys removed from contract results (reference engine wall-clock metadata only).
_VOLATILE_RESULT_KEYS: frozenset[str] = frozenset(
    {
        "computed_at",
        "utc_iso",
        "generated_at",
        "wall_clock",
        "queried_at",
        "update_timestamp_utc",
    }
)

# Operations defined by ENGINE_CONTRACT_v1.md
CONTRACT_OPERATIONS: frozenset[str] = frozenset(
    {
        "health",
        "calendar.now",
        "calendar.snapshot",
        "calendar.month",
        "calendar.registry",
        "calendar.zodiac",
        "calendar.ast",
        "cosmology.live",
        "cosmology.state",
        "state.query",  # alias → cosmology.state
        "cosmology.metadata.fields",
        "calendar.navigate.month",
        "calendar.navigate.year",
        "validation.snapshot",
        "calendar",
    }
)

CALENDAR_OPERATIONS: frozenset[str] = frozenset(
    op
    for op in CONTRACT_OPERATIONS
    if op.startswith("calendar") or op == "validation.snapshot"
)
