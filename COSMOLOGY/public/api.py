"""
Canonical COSMOLOGY runtime API — sole entrypoint for WASM / Pyodide transport.

Phase 5F: Pyodide-backed production runtime; CPython remains scientific reference.
"""

from __future__ import annotations

from typing import Any

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.metadata import get_all_field_metadata

EPOCH_ID = "ORAE_AEVARA"


class CosmologyAPI:
    """Stable embedded-engine facade — transport layers call only this class."""

    def __init__(self) -> None:
        self.engine = CosmicEngine(VSOP87Backend())

    def compute(self, t: float) -> dict[str, Any]:
        """compute_state(t) → JSON-serializable dict."""
        payload = cosmic_state_to_dict(self.engine.compute_state(t))
        payload["epoch"] = EPOCH_ID
        return payload

    def live(
        self,
        t: float,
        *,
        include_direct: bool = False,
        include_derived: bool = False,
    ) -> dict[str, Any]:
        """Full cosmology.live pipeline at atomic time t."""
        from COSMOLOGY.output.pipeline import build_live_output, live_output_to_dict

        output = build_live_output(self.engine, t)
        payload = live_output_to_dict(
            output,
            include_direct=include_direct,
            include_derived=include_derived,
        )
        payload["epoch"] = EPOCH_ID
        return payload

    def field_metadata(self) -> dict[str, Any]:
        """cosmology.metadata.fields contract payload."""
        fields = get_all_field_metadata()
        return {
            "registry": "cosmology_field_metadata_v2",
            "count": len(fields),
            "fields": fields,
            "epoch": EPOCH_ID,
        }
