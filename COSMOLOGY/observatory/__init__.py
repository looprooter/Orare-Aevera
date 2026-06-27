"""
Cosmology_v1 Observatory (Validation Layer)

External references only. May use internet-sourced data files.
NEVER modifies Core Engine calculations — compare, measure, report only.
"""

from COSMOLOGY.observatory.runner import run_observatory_snapshot
from COSMOLOGY.observatory.snapshots import OBSERVATORY_SNAPSHOTS, ObservatorySnapshot

# Backward-compatible aliases
run_validation_snapshot = run_observatory_snapshot
VALIDATION_SNAPSHOTS = OBSERVATORY_SNAPSHOTS
ValidationSnapshot = ObservatorySnapshot

__all__ = [
    "OBSERVATORY_SNAPSHOTS",
    "ObservatorySnapshot",
    "run_observatory_snapshot",
    "run_validation_snapshot",
    "VALIDATION_SNAPSHOTS",
    "ValidationSnapshot",
]
