"""Residual taxonomy — every CycleKind maps to exactly one family."""

from __future__ import annotations

from enum import Enum

from CALENDAR.events.cycles.definitions import CycleKind


class ResidualTaxonomy(str, Enum):
    """Phase 7B — residual families (orthogonal to cycle identity)."""

    ANGULAR = "angular"  # Type A — S¹ circular residual
    RATE = "rate"  # Type B — linear rate crossing (dλ/dt = 0)
    EXTREMUM = "extremum"  # Type C — scalar derivative zero + min/max
    THRESHOLD = "threshold"  # scalar level crossing (long-cycle)


KIND_TAXONOMY: dict[CycleKind, ResidualTaxonomy] = {
    CycleKind.SOLAR_ZODIAC: ResidualTaxonomy.ANGULAR,
    CycleKind.LUNAR_PHASE: ResidualTaxonomy.ANGULAR,
    CycleKind.SEASONAL: ResidualTaxonomy.ANGULAR,
    CycleKind.PLANETARY_ASPECT: ResidualTaxonomy.ANGULAR,
    CycleKind.RETROGRADE: ResidualTaxonomy.RATE,
    CycleKind.PLANETARY_RETROGRADE: ResidualTaxonomy.RATE,
    CycleKind.EARTH_ORBITAL_DISTANCE: ResidualTaxonomy.EXTREMUM,
    CycleKind.LUNAR_DISTANCE: ResidualTaxonomy.EXTREMUM,
    CycleKind.SOLAR_ACTIVITY: ResidualTaxonomy.EXTREMUM,
}


def residual_taxonomy(kind: CycleKind) -> ResidualTaxonomy:
    try:
        return KIND_TAXONOMY[kind]
    except KeyError as exc:
        raise ValueError(f"No residual taxonomy for {kind}") from exc


def kinds_for_taxonomy(taxonomy: ResidualTaxonomy) -> frozenset[CycleKind]:
    return frozenset(k for k, t in KIND_TAXONOMY.items() if t == taxonomy)
