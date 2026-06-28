"""Re-export from observatory (deprecated path)."""

from COSMOLOGY.observatory.external_reference import (
    ExternalBodyReference,
    ExternalSnapshotReference,
    external_snapshot_to_dict,
    load_external_snapshot,
)

__all__ = [
    "ExternalBodyReference",
    "ExternalSnapshotReference",
    "external_snapshot_to_dict",
    "load_external_snapshot",
]
