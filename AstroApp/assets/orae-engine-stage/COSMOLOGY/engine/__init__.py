"""
Cosmology_v1 Core Engine

Pure analytical astronomy. No internet, no APIs, no external ephemeris.

Modules owned by this subsystem:
  core/, time/, ephemeris/, astronomy/, bodies/, orientation/, utils/, reference/

Must never import from observatory/ or diagnostics/ at runtime in the computation path.
"""

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.core.state import CosmicState, EarthOrientation
from COSMOLOGY.reference.epochs import REFERENCE_EPOCHS, ReferenceEpoch

__all__ = [
    "CosmicEngine",
    "CosmicState",
    "EarthOrientation",
    "REFERENCE_EPOCHS",
    "ReferenceEpoch",
    "compute_state",
]


def compute_state(t: float) -> CosmicState:
    from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend

    return CosmicEngine(VSOP87Backend()).compute_state(t)
