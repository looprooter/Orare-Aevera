"""Re-export from observatory (deprecated path)."""

from COSMOLOGY.observatory.crosscheck import compare_body, compare_phase_to_external
from COSMOLOGY.observatory.external_reference import (
    ExternalBodyReference,
    ExternalSnapshotReference,
    external_snapshot_to_dict,
    load_external_snapshot,
)

__all__ = [
    "ExternalBodyReference",
    "ExternalSnapshotReference",
    "compare_body",
    "compare_phase_to_external",
    "external_snapshot_to_dict",
    "load_external_snapshot",
]
