"""
Cosmology_v1 — three-subsystem architecture.

A. engine/     Core Engine (Cosmology_v1 truth) — offline analytical astronomy
B. observatory/ Validation Layer — external references only
C. diagnostics/ Diagnostics Layer — human-readable explanations
"""

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.core.state import CosmicState

__all__ = ["CosmicEngine", "CosmicState", "VSOP87Backend", "compute_state"]


def compute_state(t: float) -> CosmicState:
    """V1-compatible entry point using default VSOP87 backend."""
    from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend

    return CosmicEngine(VSOP87Backend()).compute_state(t)


def __getattr__(name: str):
    if name == "VSOP87Backend":
        from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend

        return VSOP87Backend
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
