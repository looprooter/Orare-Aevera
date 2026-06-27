"""Backward-compatible shim — use COSMOLOGY.observatory instead."""

from COSMOLOGY.observatory import (
    OBSERVATORY_SNAPSHOTS,
    ObservatorySnapshot,
    run_observatory_snapshot,
    run_validation_snapshot,
)

VALIDATION_SNAPSHOTS = OBSERVATORY_SNAPSHOTS
ValidationSnapshot = ObservatorySnapshot

__all__ = [
    "VALIDATION_SNAPSHOTS",
    "ValidationSnapshot",
    "run_validation_snapshot",
    "run_observatory_snapshot",
]
