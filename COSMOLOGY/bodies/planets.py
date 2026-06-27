from __future__ import annotations

from typing import TYPE_CHECKING

from COSMOLOGY.ephemeris.base import BodyPosition
from COSMOLOGY.utils.constants import PLANETS

if TYPE_CHECKING:
    from COSMOLOGY.core.engine import CosmicEngine


def all_planets(engine: CosmicEngine, t: float) -> dict[str, BodyPosition]:
    return {
        p: engine.compute_planet_state(p, t).to_body_position() for p in PLANETS
    }
