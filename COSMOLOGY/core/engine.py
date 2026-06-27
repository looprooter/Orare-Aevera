"""CosmicEngine — unified state computation."""

from __future__ import annotations

import time

from COSMOLOGY.astronomy.lunar import lunar_nodes, lunar_phase_angle
from COSMOLOGY.bodies.planets import all_planets
from COSMOLOGY.core.state import CosmicState, EarthOrientation
from COSMOLOGY.ephemeris.base import EphemerisBackend
from COSMOLOGY.ephemeris.planet_pipeline import CANONICAL_PLANET_BODIES, PlanetState
from COSMOLOGY.orientation.iau2000b import iau2000b_nutation
from COSMOLOGY.orientation.obliquity import mean_obliquity_deg, true_obliquity_deg
from COSMOLOGY.orientation.precession import iau2006_precession_angles, precession_angle
from COSMOLOGY.time.julian_date import julian_date
from COSMOLOGY.time.scales import compute_time_scales


class CosmicEngine:
    """Deterministic time-to-cosmos engine with pluggable ephemeris."""

    def __init__(self, backend: EphemerisBackend) -> None:
        self.backend = backend

    def compute_planet_state(self, body: str, t: float) -> PlanetState:
        """Canonical planetary pipeline entry (VSOP87B L/B/R → Cartesian → velocity)."""
        key = body.lower()
        if key not in CANONICAL_PLANET_BODIES:
            raise ValueError(f"Unknown canonical body: {body}")
        compute = getattr(self.backend, "compute_planet_state", None)
        if compute is None:
            raise TypeError(
                f"{type(self.backend).__name__} does not implement compute_planet_state; "
                "production requires VSOP87Backend"
            )
        return compute(key, t)

    def compute_state(self, t: float) -> CosmicState:
        times = compute_time_scales(t)
        sun = self.backend.sun_position(t)
        moon = self.backend.moon_position(t)
        earth = self.compute_planet_state("earth", t).to_body_position()
        planets = all_planets(self, t)
        dpsi, deps = iau2000b_nutation(t)
        asc, desc = lunar_nodes(t)

        orientation = EarthOrientation(
            precession_rad=precession_angle(t),
            nutation_longitude_deg=dpsi,
            nutation_obliquity_deg=deps,
            obliquity_mean_deg=mean_obliquity_deg(t),
            obliquity_true_deg=true_obliquity_deg(t),
            precession_angles=iau2006_precession_angles(t),
        )

        return CosmicState(
            t=t,
            time=times,
            sun=sun,
            moon=moon,
            planets=planets,
            earth=earth,
            lunar_phase_deg=lunar_phase_angle(t, self.backend),
            lunar_nodes=(asc, desc),
            orientation=orientation,
            julian_date=times.jd,
        )

    def benchmark(self, t: float, n: int = 100) -> float:
        """Return mean milliseconds per compute_state over n iterations."""
        start = time.perf_counter()
        for _ in range(n):
            self.compute_state(t)
        elapsed = (time.perf_counter() - start) * 1000.0
        return elapsed / n

    def compute_ssb(self, t: float):
        """Solar System Barycenter state at atomic time t (additive Phase 10 API)."""
        from COSMOLOGY.astronomy.solar_system_barycenter import compute_ssb_at_time

        return compute_ssb_at_time(self, t)

    def compute_body_reference_states(self, body: str, t: float, *, epoch_label: str = ""):
        """Heliocentric and barycentric views for one body (additive Phase 10 API)."""
        from COSMOLOGY.astronomy.solar_system_barycenter import compute_body_reference_states

        return compute_body_reference_states(self, body, t, epoch_label=epoch_label)

    def sun_barycentric_state(self, t: float):
        """Sun position/velocity relative to SSB (additive Phase 10 API)."""
        from COSMOLOGY.astronomy.solar_system_barycenter import sun_barycentric_state

        return sun_barycentric_state(self.compute_ssb(t))

    def compute_emb_state(self, t: float):
        """Earth–Moon barycenter heliocentric state (additive Phase 12 API)."""
        from COSMOLOGY.astronomy.earth_moon_barycenter import compute_emb_at_time, emb_to_state_vector

        emb = compute_emb_at_time(self, t)
        return emb_to_state_vector(emb, epoch_label=f"t={t}")

    def compute_earth_reference_states(self, t: float, *, epoch_label: str = ""):
        """Geocenter + EMB dual-reference Earth states (additive Phase 12 API)."""
        from COSMOLOGY.astronomy.earth_moon_barycenter import compute_earth_reference_states

        return compute_earth_reference_states(self, t, epoch_label=epoch_label)
