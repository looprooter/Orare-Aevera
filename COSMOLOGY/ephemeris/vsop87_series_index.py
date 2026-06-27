"""Auto-generated VSOP87B series index (Phase 9). Do not edit by hand."""
from __future__ import annotations

from COSMOLOGY.ephemeris import vsop87_earth_expanded as _earth
from COSMOLOGY.ephemeris import vsop87_planet_l_data as _l
from COSMOLOGY.ephemeris import vsop87_planet_rb_data as _rb

PLANET_L0_CONSTANT: dict[str, float] = {
    "mercury": _l.MERCURY_L0[0][0],
    "venus": _l.VENUS_L0[0][0],
    "mars": _l.MARS_L0[0][0],
    "jupiter": _l.JUPITER_L0[0][0],
    "saturn": _l.SATURN_L0[0][0],
    "uranus": _l.URANUS_L0[0][0],
    "neptune": _l.NEPTUNE_L0[0][0],
}

def _levels(mod, prefix: str, letter: str, n: int) -> list:
    out = []
    for i in range(n + 1):
        name = f"{prefix}_{letter}{i}"
        if hasattr(mod, name):
            out.append(getattr(mod, name))
    return out

PLANET_L_SERIES: dict[str, list] = {
    "mercury": _levels(_l, "MERCURY", "L", 4),
    "venus": _levels(_l, "VENUS", "L", 4),
    "mars": _levels(_l, "MARS", "L", 4),
    "jupiter": _levels(_l, "JUPITER", "L", 4),
    "saturn": _levels(_l, "SATURN", "L", 4),
    "uranus": _levels(_l, "URANUS", "L", 4),
    "neptune": _levels(_l, "NEPTUNE", "L", 4),
}

PLANET_B_SERIES: dict[str, list] = {
    "mercury": _levels(_rb, "MERCURY", "B", 3),
    "venus": _levels(_rb, "VENUS", "B", 3),
    "mars": _levels(_rb, "MARS", "B", 3),
    "jupiter": _levels(_rb, "JUPITER", "B", 3),
    "saturn": _levels(_rb, "SATURN", "B", 3),
    "uranus": _levels(_rb, "URANUS", "B", 3),
    "neptune": _levels(_rb, "NEPTUNE", "B", 3),
}

PLANET_R_SERIES: dict[str, list] = {
    "mercury": _levels(_rb, "MERCURY", "R", 3),
    "venus": _levels(_rb, "VENUS", "R", 3),
    "mars": _levels(_rb, "MARS", "R", 3),
    "jupiter": _levels(_rb, "JUPITER", "R", 3),
    "saturn": _levels(_rb, "SATURN", "R", 3),
    "uranus": _levels(_rb, "URANUS", "R", 3),
    "neptune": _levels(_rb, "NEPTUNE", "R", 3),
}

EARTH_L_SERIES = _levels(_earth, 'EARTH', 'L', 4)
EARTH_B_SERIES = _levels(_earth, 'EARTH', 'B', 3)
EARTH_R_SERIES = _levels(_earth, 'EARTH', 'R', 3)
EARTH_L0_CONSTANT = _earth.EARTH_L0[0][0]
IMPLEMENTATION_LEVEL = 'VSOP87B_L0-L4_B0-B3_R0-R3'

