"""
COSMOLOGY live output pipeline (Phase 17B).

CosmicEngine → Direct Metrics → Derived Metrics → View Model → UI

Independent of CALENDAR / EVENT_RESOLVER. No crossover.
"""

from COSMOLOGY.output.pipeline import build_live_output, live_output_to_dict

__all__ = ["build_live_output", "live_output_to_dict"]
