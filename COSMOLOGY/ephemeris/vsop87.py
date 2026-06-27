"""VSOP87B ephemeris backend — production; planets via canonical pipeline only."""



from __future__ import annotations



import math



from COSMOLOGY.astronomy.geometry import (

    aberration_longitude_deg,

    apply_light_time_correction,

    ecliptic_to_ra_dec,

)

from COSMOLOGY.ephemeris.base import BodyPosition, EphemerisBackend

from COSMOLOGY.ephemeris.planet_pipeline import (
    CANONICAL_PLANET_BODIES,
    PlanetState,
    compute_vsop87b_planet_state,
)

from COSMOLOGY.ephemeris.planet_velocity import attach_velocity

from COSMOLOGY.orientation.obliquity import mean_obliquity_deg

from COSMOLOGY.utils.frames import CoordinateFrame, EphemerisSource, ReferenceCenter

from COSMOLOGY.utils.math import normalize_degrees, rad_to_deg

from COSMOLOGY.utils.vectors import cartesian_to_spherical, spherical_to_cartesian





class VSOP87Backend(EphemerisBackend):

    """VSOP87B truncated L/B/R — all planets through planet_pipeline."""



    def compute_planet_state(self, body: str, t: float) -> PlanetState:

        return compute_vsop87b_planet_state(body, t)



    def earth_heliocentric(self, t: float) -> BodyPosition:

        return self.compute_planet_state("earth", t).to_body_position()



    def planet_position(self, planet: str, t: float) -> BodyPosition:

        key = planet.lower()

        if key not in CANONICAL_PLANET_BODIES or key == "earth":

            raise ValueError(f"Unknown planet: {planet}")

        return self.compute_planet_state(key, t).to_body_position()



    def _sun_geocentric_body(self, t: float) -> BodyPosition:

        """Geocentric Sun from heliocentric Earth (canonical pipeline, no velocity)."""

        earth = compute_vsop87b_planet_state("earth", t)

        pos = -earth.position_au

        lon, lat, dist = cartesian_to_spherical(pos)

        lon_deg = normalize_degrees(rad_to_deg(lon))

        lat_deg = rad_to_deg(lat)



        dist_lt = apply_light_time_correction(dist, t)

        ab_corr = aberration_longitude_deg(t, earth.position_au)

        lon_app = normalize_degrees(lon_deg + ab_corr)



        pos_corr = spherical_to_cartesian(

            math.radians(lon_app), lat, dist_lt

        )

        eps = math.radians(mean_obliquity_deg(t))

        ra, dec = ecliptic_to_ra_dec(pos_corr, eps)



        return BodyPosition(

            name="sun",

            ecliptic_longitude_deg=lon_app,

            ecliptic_latitude_deg=lat_deg,

            distance_au=dist_lt,

            position_au=pos_corr,

            ra_deg=ra,

            dec_deg=dec,

            frame=CoordinateFrame.ECLIPTIC_J2000,

            center=ReferenceCenter.GEOCENTRIC,

            ephemeris_source=EphemerisSource.VSOP87,

        )



    def sun_position(self, t: float) -> BodyPosition:

        def _sun_pos(tt: float) -> BodyPosition:

            return self._sun_geocentric_body(tt)



        body = self._sun_geocentric_body(t)

        return attach_velocity(body, self, t, _sun_pos)



    def moon_position(self, t: float) -> BodyPosition:

        from COSMOLOGY.astronomy.lunar import lunar_position_enhanced



        return lunar_position_enhanced(t, sun_backend=self)


