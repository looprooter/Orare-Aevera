"""CosmologyAPI — CPython reference parity for Pyodide entrypoint (Phase 5F)."""

from __future__ import annotations

from COSMOLOGY.public.api import CosmologyAPI, EPOCH_ID

CERTIFIED_T = 631152000.0


def test_pyodide_cosmology_compute_state() -> None:
    result = CosmologyAPI().compute(CERTIFIED_T)

    assert "sun" in result
    assert "moon" in result
    assert "planets" in result
    assert result["epoch"] == EPOCH_ID
    assert isinstance(result["t"], float)
