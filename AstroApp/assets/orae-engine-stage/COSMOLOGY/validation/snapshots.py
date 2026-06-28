"""Re-export from observatory (deprecated path)."""

from COSMOLOGY.observatory.snapshots import OBSERVATORY_SNAPSHOTS as VALIDATION_SNAPSHOTS
from COSMOLOGY.observatory.snapshots import ObservatorySnapshot as ValidationSnapshot

__all__ = ["VALIDATION_SNAPSHOTS", "ValidationSnapshot"]
