"""
Diagnostics Layer — human-readable explanations.

Never modifies Core Engine calculations. Formats and annotates output only.
"""

from COSMOLOGY.diagnostics.explain import explain_cosmic_state
from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter
from COSMOLOGY.diagnostics.lunar import (
    LunarPipelineDiagnostics,
    lunar_pipeline_diagnostics,
    lunar_pipeline_to_dict,
)
from COSMOLOGY.diagnostics.serialize import cosmic_state_to_dict

__all__ = [
    "CoordinateFrame",
    "EphemerisSource",
    "ReferenceCenter",
    "LunarPipelineDiagnostics",
    "cosmic_state_to_dict",
    "explain_cosmic_state",
    "lunar_pipeline_diagnostics",
    "lunar_pipeline_to_dict",
]
