"""
Static canonical field metadata registry.

Descriptive only — no engine, derived, or React imports.
"""

from __future__ import annotations

from COSMOLOGY.metadata.field_types import FieldMetadata

_DEV = ("developer",)
_DEV_ASTRO = ("developer", "astronomy")
_ALL = ("developer", "astronomy", "astrology")

_FAMILY_PRIORITY_BASE: dict[str, int] = {
    "distance": 100,
    "position": 110,
    "velocity": 200,
    "angular_rate": 300,
    "coordinate": 310,
    "motion": 320,
    "angular_separation": 330,
    "orbital_rate": 400,
    "illumination": 500,
    "orientation": 600,
    "metadata": 750,
    "time": 780,
}

_FAMILY_INTERPRETATION: dict[str, str] = {
    "distance": "Separation between reference centers or along the line of sight.",
    "position": "Cartesian placement in the ecliptic J2000 frame.",
    "velocity": "Instantaneous translational motion of the body.",
    "angular_rate": "Apparent angular speed along ecliptic longitude or latitude.",
    "coordinate": "Angular position on the celestial sphere.",
    "motion": "Qualitative apparent motion state relative to the zodiac.",
    "angular_separation": "Angular gap between two bodies on the celestial sphere.",
    "orbital_rate": "Radial approach or recession along the observer-body line.",
    "illumination": "Sun-target-observer lighting geometry and lunar phase.",
    "orientation": "Earth orientation parameter affecting equatorial transforms.",
    "metadata": "Unit-conversion descriptor attached to enriched quantities.",
    "time": "Pipeline time coordinate or Julian Date scale.",
}

_FIELD_OVERRIDES: dict[str, dict[str, object]] = {
    "distance_km": {
        "short_description": "Distance in kilometers from the reference center.",
        "interpretation": "Distance between two celestial reference frames.",
        "examples": ("Moon ≈ 384,400 km", "Mars: 55M–400M km"),
        "related_fields": ("distance_au", "distance_million_km", "distance_rate_km_per_day"),
        "display_priority": 101,
    },
    "velocity_km_per_s": {
        "short_description": "Scalar speed in kilometers per second.",
        "interpretation": "How fast the body moves through space in human-scale units.",
        "examples": ("Earth orbital speed ≈ 29.8 km/s", "Moon ≈ 1.0 km/s"),
        "related_fields": ("velocity_km_per_day", "speed_au_per_day"),
        "display_priority": 201,
    },
    "longitude_rate_arcsec_per_hour": {
        "short_description": "Ecliptic longitude rate in arcseconds per hour.",
        "interpretation": "Apparent zodiacal speed — useful for retrograde and station timing.",
        "examples": ("Moon ≈ 500–900 arcsec/hour", "Saturn retrograde ≈ negative rate"),
        "related_fields": ("longitude_rate_deg_per_day", "heliocentric_longitude_rate_arcsec_per_hour"),
        "display_priority": 301,
    },
    "illumination_percent": {
        "short_description": "Illuminated disk fraction as a percentage.",
        "interpretation": "How much of the visible disk is sunlit from the observer.",
        "examples": ("Full Moon ≈ 100%", "Quarter Moon ≈ 50%"),
        "related_fields": ("illumination_fraction", "phase_angle_deg"),
        "display_priority": 501,
    },
    "perigee_candidate": {
        "short_description": "Moon near closest approach to Earth.",
        "interpretation": (
            "Point of closest approach of the Moon to Earth during its "
            "current orbital cycle."
        ),
        "display_priority": 505,
    },
    "apogee_candidate": {
        "short_description": "Moon near farthest separation from Earth.",
        "interpretation": (
            "Point of farthest separation of the Moon from Earth during its "
            "current orbital cycle."
        ),
        "display_priority": 506,
    },
    "elongation_deg": {
        "short_description": "Solar Elongation",
        "interpretation": (
            "Angular separation between the Moon and the Sun as seen from Earth. "
            "Range 0°–180°: 0° New Moon, 90° First/Last Quarter, 180° Full Moon."
        ),
        "examples": ("0° New Moon", "90° First/Last Quarter", "180° Full Moon"),
        "display_priority": 504,
    },
    "ast_mayan_atomic_s": {
        "short_description": "Mayan Atomic Time",
        "interpretation": (
            "Represents the engine's unified time coordinate from which all "
            "astronomical states are computed. Monotonic and continuous; "
            "independent of time zones and civil calendars."
        ),
        "related_fields": ("ast_oracle_time", "utc_iso", "julian_date"),
        "display_priority": 781,
    },
    "ast_oracle_time": {
        "short_description": "AST (Aevaran Calendar Time)",
        "interpretation": (
            "Provides the current moment expressed within the Aevaran calendar system "
            "while remaining synchronized with UTC."
        ),
        "examples": ("30/3/14 04:16:08", "30/3/14 04:16:08.317"),
        "related_fields": ("ast_mayan_atomic_s", "utc_iso", "julian_date"),
        "display_priority": 782,
    },
    "utc_iso": {
        "short_description": "Coordinated Universal Time",
        "interpretation": (
            "Represents Earth's globally coordinated clock independent of local time zones."
        ),
        "examples": ("2026-06-19 14:23:08", "2026-06-19 14:23:08.317"),
        "related_fields": ("ast_oracle_time", "julian_date", "ast_mayan_atomic_s"),
        "display_priority": 783,
    },
    "julian_date": {
        "short_description": "Julian Date",
        "interpretation": (
            "Astronomers use Julian Date because it provides a single uninterrupted "
            "time axis for calculations and ephemerides."
        ),
        "examples": ("2461205.0994",),
        "related_fields": ("utc_iso", "tt_seconds_since_j2000", "ast_mayan_atomic_s"),
        "display_priority": 784,
    },
    "approaching_sun": {
        "short_description": "Approaching the Sun",
        "interpretation": "The body is moving toward perihelion.",
        "display_priority": 411,
    },
    "receding_from_sun": {
        "short_description": "Receding from the Sun",
        "interpretation": "The body is moving away from perihelion toward aphelion.",
        "display_priority": 412,
    },
    "perihelion_candidate": {
        "short_description": "Perihelion candidate",
        "interpretation": (
            "Indicates that the body may presently be near the minimum point "
            "of its solar distance during the current orbital cycle."
        ),
        "display_priority": 413,
    },
    "aphelion_candidate": {
        "short_description": "Aphelion candidate",
        "interpretation": (
            "Indicates that the body may presently be near the maximum point "
            "of its solar distance during the current orbital cycle."
        ),
        "display_priority": 414,
    },
    "approaching_earth": {
        "short_description": "Approaching Earth",
        "interpretation": "The Moon's distance from Earth is currently decreasing.",
        "display_priority": 415,
    },
    "receding_from_earth": {
        "short_description": "Receding from Earth",
        "interpretation": "The Moon's distance from Earth is currently increasing.",
        "display_priority": 416,
    },
    "aspect_conjunction": {
        "short_description": "Conjunction",
        "interpretation": "Bodies share nearly the same celestial longitude.",
        "display_priority": 331,
    },
    "aspect_opposition": {
        "short_description": "Opposition",
        "interpretation": "Bodies are separated by approximately 180°.",
        "display_priority": 332,
    },
    "aspect_trine": {
        "short_description": "Trine",
        "interpretation": "Bodies are separated by approximately 120°.",
        "display_priority": 333,
    },
    "aspect_square": {
        "short_description": "Square",
        "interpretation": "Bodies are separated by approximately 90°.",
        "display_priority": 334,
    },
    "aspect_sextile": {
        "short_description": "Sextile",
        "interpretation": "Bodies are separated by approximately 60°.",
        "display_priority": 335,
    },
    "aspect_quincunx": {
        "short_description": "Quincunx",
        "interpretation": "Bodies are separated by approximately 150°.",
        "display_priority": 336,
    },
    "closeness_tight": {
        "short_description": "Tight",
        "interpretation": "Very close to the exact aspect angle.",
        "display_priority": 337,
    },
    "closeness_moderate": {
        "short_description": "Moderate",
        "interpretation": "Near the exact aspect angle.",
        "display_priority": 338,
    },
    "closeness_loose": {
        "short_description": "Loose",
        "interpretation": "Broad alignment with the aspect angle.",
        "display_priority": 339,
    },
    "separation": {
        "short_description": "Separation",
        "interpretation": "Angular separation between the two bodies.",
        "display_priority": 340,
    },
    "closeness": {
        "short_description": "Closeness",
        "interpretation": (
            "Qualitative measure of how closely the bodies approach "
            "the exact aspect angle."
        ),
        "display_priority": 341,
    },
    "phase_angle_deg": {
        "short_description": "Phase angle",
        "interpretation": "Determines the Moon's visible phase.",
        "related_fields": (
            "illumination_percent",
            "elongation_deg",
            "illumination_fraction",
        ),
        "display_priority": 500,
    },
    "exact": {
        "short_description": "Exact Alignment",
        "interpretation": "The aspect is at peak geometric alignment.",
        "examples": (
            "Sun–Moon conjunction at New Moon",
            "Sun–Moon opposition at Full Moon",
        ),
        "related_fields": ("applying", "separating", "orb_deg", "separation_deg"),
        "display_priority": 342,
    },
    "applying": {
        "short_description": "Applying",
        "interpretation": (
            "The aspect is strengthening and has not yet reached its peak."
        ),
        "examples": (
            "Current separation 92°, square at 90° — bodies moving toward 90°",
        ),
        "related_fields": ("exact", "separating", "orb_deg"),
        "display_priority": 343,
    },
    "separating": {
        "short_description": "Separating",
        "interpretation": (
            "The aspect has already reached peak alignment and is gradually weakening."
        ),
        "examples": (
            "Current separation 88°, square at 90° — bodies moving away from 90°",
        ),
        "related_fields": ("exact", "applying", "orb_deg"),
        "display_priority": 344,
    },
    "obliquity_mean_deg": {
        "short_description": "Mean Obliquity ε₀",
        "interpretation": (
            "The average tilt of Earth's rotational axis relative to the ecliptic, "
            "excluding short-period oscillations."
        ),
        "display_priority": 601,
    },
    "obliquity_true_deg": {
        "short_description": "True Obliquity ε",
        "interpretation": (
            "The actual tilt of Earth's rotational axis after accounting for nutation."
        ),
        "related_fields": ("obliquity_mean_deg", "nutation_obliquity_deg"),
        "display_priority": 602,
    },
    "nutation_longitude_deg": {
        "short_description": "Nutation in Longitude Δψ",
        "interpretation": (
            "A small oscillation in Earth's orientation that shifts celestial longitudes."
        ),
        "related_fields": ("nutation_obliquity_deg", "obliquity_true_deg"),
        "display_priority": 603,
    },
    "nutation_obliquity_deg": {
        "short_description": "Nutation in Obliquity Δε",
        "interpretation": (
            "A small oscillation in Earth's axial tilt."
        ),
        "related_fields": ("nutation_longitude_deg", "obliquity_true_deg"),
        "display_priority": 604,
    },
    "precession_since_j2000_deg": {
        "short_description": "Precession since J2000",
        "interpretation": (
            "The accumulated change in Earth's axial orientation relative to the "
            "standard astronomical epoch J2000."
        ),
        "related_fields": ("precession_since_mayan_epoch_deg", "precession_angle_zeta_arcsec"),
        "display_priority": 605,
    },
    "precession_since_mayan_epoch_rad": {
        "short_description": "Precession since Mayan Epoch (rad)",
        "interpretation": (
            "The accumulated change in Earth's axial orientation relative to the "
            "Mayan epoch reference date."
        ),
        "related_fields": ("precession_since_mayan_epoch_deg", "precession_since_j2000_deg"),
        "display_priority": 606,
    },
    "precession_since_mayan_epoch_deg": {
        "short_description": "Precession since Mayan Epoch",
        "interpretation": (
            "The accumulated change in Earth's axial orientation relative to the "
            "Mayan epoch reference date."
        ),
        "related_fields": ("precession_since_mayan_epoch_rad", "precession_since_j2000_deg"),
        "display_priority": 607,
    },
    "precession_angle_zeta_arcsec": {
        "short_description": "IAU Precession Angle ζ",
        "interpretation": "First rotation angle used in the IAU precession model.",
        "related_fields": ("precession_angle_z_arcsec", "precession_angle_theta_arcsec"),
        "display_priority": 608,
    },
    "precession_angle_z_arcsec": {
        "short_description": "IAU Precession Angle z",
        "interpretation": "Second rotation angle used in the IAU precession model.",
        "related_fields": ("precession_angle_zeta_arcsec", "precession_angle_theta_arcsec"),
        "display_priority": 609,
    },
    "precession_angle_theta_arcsec": {
        "short_description": "IAU Precession Angle θ",
        "interpretation": "Third rotation angle used in the IAU precession model.",
        "related_fields": ("precession_angle_zeta_arcsec", "precession_angle_z_arcsec"),
        "display_priority": 610,
    },
    "ascending_node_deg": {
        "short_description": "Ascending Node ☊",
        "interpretation": (
            "The ecliptic longitude where the Moon crosses from south to north "
            "of the ecliptic plane."
        ),
        "related_fields": ("descending_node_deg", "ecliptic_longitude_deg"),
        "display_priority": 511,
    },
    "descending_node_deg": {
        "short_description": "Descending Node ☋",
        "interpretation": (
            "The ecliptic longitude where the Moon crosses from north to south "
            "of the ecliptic plane."
        ),
        "related_fields": ("ascending_node_deg", "ecliptic_longitude_deg"),
        "display_priority": 512,
    },
    "reference_origin": {
        "short_description": "Reference Origin",
        "interpretation": (
            "The astronomical or traditional anchor that defines where this sidereal "
            "frame places zero Aries relative to the tropical zodiac."
        ),
        "display_priority": 620,
    },
    "reference_star": {
        "short_description": "Reference Star",
        "interpretation": (
            "The star or star-pair tradition associated with calibrating this "
            "sidereal reference frame."
        ),
        "display_priority": 621,
    },
    "reference_epoch_label": {
        "short_description": "Reference Epoch",
        "interpretation": (
            "Historical epoch associated with this sidereal convention. Different "
            "traditions choose different anchor dates when defining their frame."
        ),
        "display_priority": 622,
    },
    "current_ayanamsha_deg": {
        "short_description": "Current Ayanamsha",
        "interpretation": (
            "The angular offset between tropical and this sidereal zodiac at the "
            "current epoch. Computed as a convention layered on existing IAU "
            "precession — not a separate physical force."
        ),
        "related_fields": ("precession_since_j2000_deg",),
        "display_priority": 623,
    },
    "ayanamsha_fagan_bradley_deg": {
        "short_description": "Fagan–Bradley Ayanamsha",
        "interpretation": (
            "Sidereal offset for the Fagan–Bradley convention at the current epoch."
        ),
        "display_priority": 624,
    },
    "ayanamsha_lahiri_deg": {
        "short_description": "Lahiri Ayanamsha",
        "interpretation": (
            "Sidereal offset for the Lahiri (Chitrapaksha) convention at the current epoch."
        ),
        "display_priority": 625,
    },
    "ayanamsha_raman_deg": {
        "short_description": "Raman Ayanamsha",
        "interpretation": "Sidereal offset for the Raman convention at the current epoch.",
        "display_priority": 626,
    },
    "ayanamsha_krishnamurti_deg": {
        "short_description": "Krishnamurti Ayanamsha",
        "interpretation": (
            "Sidereal offset for the Krishnamurti (KP) convention at the current epoch."
        ),
        "display_priority": 627,
    },
    "ayanamsha_yukteswar_deg": {
        "short_description": "Yukteswar Ayanamsha",
        "interpretation": (
            "Sidereal offset for the Yukteswar convention at the current epoch."
        ),
        "display_priority": 628,
    },
}


def _short_description_from(description: str) -> str:
    sentence = description.split(".")[0].strip()
    if sentence and not sentence.endswith("."):
        sentence += "."
    return sentence


def _auto_related_fields(field_id: str, canonical_source: str | None) -> tuple[str, ...] | None:
    related: list[str] = []
    if canonical_source:
        root = canonical_source.split(".")[0]
        if root != field_id:
            related.append(root)
    if field_id.endswith("_km") and field_id.replace("_km", "_au") in _ALL_ENTRY_IDS:
        au_id = field_id.replace("_km", "_au")
        if au_id not in related:
            related.append(au_id)
    if field_id.endswith("_km_per_s"):
        day_id = field_id.replace("_km_per_s", "_km_per_day")
        if day_id in _ALL_ENTRY_IDS and day_id not in related:
            related.append(day_id)
    return tuple(related) if related else None


def _finalize_entry(entry: FieldMetadata) -> FieldMetadata:
    overrides = _FIELD_OVERRIDES.get(entry.id, {})
    short_description = overrides.get("short_description") or _short_description_from(entry.description)
    interpretation = overrides.get("interpretation") or _FAMILY_INTERPRETATION.get(entry.family)
    display_priority = overrides.get("display_priority")
    if display_priority is None:
        base = _FAMILY_PRIORITY_BASE.get(entry.family, 700)
        display_priority = base + (1 if entry.is_human_scale else 0)

    examples = overrides.get("examples")
    related_fields = overrides.get("related_fields")
    if related_fields is None:
        related_fields = _auto_related_fields(entry.id, entry.canonical_source)

    return FieldMetadata(
        id=entry.id,
        label=entry.label,
        description=entry.description,
        unit=entry.unit,
        canonical_source=entry.canonical_source,
        family=entry.family,
        category=entry.category,
        layer=entry.layer,
        is_human_scale=entry.is_human_scale,
        is_canonical=entry.is_canonical,
        visible_in=entry.visible_in,
        short_description=str(short_description),
        examples=tuple(examples) if examples else None,
        related_fields=tuple(related_fields) if related_fields else None,
        display_priority=int(display_priority),
        interpretation=str(interpretation) if interpretation else None,
    )


def _f(
    field_id: str,
    *,
    description: str,
    family: str,
    category: str,
    layer: str,
    unit: str | None = None,
    canonical_source: str | None = None,
    is_human_scale: bool = False,
    is_canonical: bool = False,
    visible_in: tuple[str, ...] = _ALL,
    short_description: str | None = None,
    interpretation: str | None = None,
    examples: tuple[str, ...] | None = None,
    related_fields: tuple[str, ...] | None = None,
    display_priority: int | None = None,
) -> FieldMetadata:
    base = FieldMetadata(
        id=field_id,
        label=field_id,
        description=description,
        unit=unit,
        canonical_source=canonical_source,
        family=family,
        category=category,
        layer=layer,  # type: ignore[arg-type]
        is_human_scale=is_human_scale,
        is_canonical=is_canonical,
        visible_in=visible_in,
        short_description=short_description,
        interpretation=interpretation,
        examples=examples,
        related_fields=related_fields,
        display_priority=display_priority,
    )
    if any((short_description, interpretation, examples, related_fields, display_priority)):
        return _finalize_entry(base)
    return base


# ── Distance (canonical + human-scale) ───────────────────────────────────────

_DISTANCE_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "distance_au",
        description="Distance between the reference center and the body in astronomical units.",
        unit="AU",
        family="distance",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "distance_km",
        description="Distance between the reference center and the body in kilometers.",
        unit="km",
        canonical_source="distance_au",
        family="distance",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "distance_million_km",
        description="Distance between the reference center and the body in millions of kilometers.",
        unit="million km",
        canonical_source="distance_au",
        family="distance",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "distance_from_ssb_km",
        description="Distance of the body from the solar system barycenter in kilometers.",
        unit="km",
        family="distance",
        category="barycentric",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "distance_from_sun_km",
        description="Distance of the solar system barycenter from the Sun in kilometers.",
        unit="km",
        family="distance",
        category="barycentric",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "emb_offset_km",
        description="Offset of the Earth-Moon barycenter from Earth's center in kilometers.",
        unit="km",
        family="distance",
        category="barycentric",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
)

# ── Position (Cartesian) ─────────────────────────────────────────────────────

_POSITION_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "x",
        description="Ecliptic J2000 Cartesian position component along the X axis in AU.",
        unit="AU",
        family="position",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "y",
        description="Ecliptic J2000 Cartesian position component along the Y axis in AU.",
        unit="AU",
        family="position",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "z",
        description="Ecliptic J2000 Cartesian position component along the Z axis in AU.",
        unit="AU",
        family="position",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "x_km",
        description="Ecliptic J2000 Cartesian position component along the X axis in kilometers.",
        unit="km",
        canonical_source="x",
        family="position",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "y_km",
        description="Ecliptic J2000 Cartesian position component along the Y axis in kilometers.",
        unit="km",
        canonical_source="y",
        family="position",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "z_km",
        description="Ecliptic J2000 Cartesian position component along the Z axis in kilometers.",
        unit="km",
        canonical_source="z",
        family="position",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
)

# ── Velocity (canonical + human-scale) ───────────────────────────────────────

_VELOCITY_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "speed_au_per_day",
        description="Scalar speed of the body in astronomical units per day.",
        unit="AU/day",
        family="velocity",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "velocity_km_per_day",
        description="Scalar speed of the body in kilometers per day.",
        unit="km/day",
        canonical_source="speed_au_per_day",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "velocity_km_per_s",
        description="Scalar speed of the body in kilometers per second.",
        unit="km/s",
        canonical_source="speed_au_per_day",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_ALL,
    ),
    _f(
        "vx_km_per_day",
        description="Cartesian velocity component along X in kilometers per day.",
        unit="km/day",
        canonical_source="velocity_au_per_day.x",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "vy_km_per_day",
        description="Cartesian velocity component along Y in kilometers per day.",
        unit="km/day",
        canonical_source="velocity_au_per_day.y",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "vz_km_per_day",
        description="Cartesian velocity component along Z in kilometers per day.",
        unit="km/day",
        canonical_source="velocity_au_per_day.z",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "vx_km_per_s",
        description="Cartesian velocity component along X in kilometers per second.",
        unit="km/s",
        canonical_source="velocity_au_per_day.x",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "vy_km_per_s",
        description="Cartesian velocity component along Y in kilometers per second.",
        unit="km/s",
        canonical_source="velocity_au_per_day.y",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "vz_km_per_s",
        description="Cartesian velocity component along Z in kilometers per second.",
        unit="km/s",
        canonical_source="velocity_au_per_day.z",
        family="velocity",
        category="geocentric",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
)

# ── Distance rates ───────────────────────────────────────────────────────────

_DISTANCE_RATE_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "distance_rate_au_per_day",
        description="Rate of change of distance in astronomical units per day.",
        unit="AU/day",
        family="orbital_rate",
        category="orbital",
        layer="derived",
        is_canonical=True,
    ),
    _f(
        "distance_rate_km_per_day",
        description="Rate of change of distance in kilometers per day.",
        unit="km/day",
        canonical_source="distance_rate_au_per_day",
        family="orbital_rate",
        category="orbital",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "distance_rate_km_per_s",
        description="Rate of change of distance in kilometers per second.",
        unit="km/s",
        canonical_source="distance_rate_au_per_day",
        family="orbital_rate",
        category="orbital",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "heliocentric_distance_rate_au_per_day",
        description="Heliocentric distance rate in astronomical units per day.",
        unit="AU/day",
        family="orbital_rate",
        category="motion",
        layer="derived",
        is_canonical=True,
    ),
)

# ── Angular rates ────────────────────────────────────────────────────────────

_ANGULAR_RATE_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "longitude_rate_deg_per_day",
        description="Rate of change of ecliptic longitude in degrees per day.",
        unit="deg/day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_canonical=True,
    ),
    _f(
        "heliocentric_longitude_rate_deg_per_day",
        description="Heliocentric ecliptic longitude rate in degrees per day.",
        unit="deg/day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_canonical=True,
    ),
    _f(
        "geocentric_longitude_rate_deg_per_day",
        description="Geocentric ecliptic longitude rate in degrees per day.",
        unit="deg/day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_canonical=True,
    ),
    _f(
        "latitude_rate_deg_per_day",
        description="Rate of change of ecliptic latitude in degrees per day.",
        unit="deg/day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_canonical=True,
    ),
    _f(
        "longitude_rate_arcsec_per_hour",
        description="Angular motion in ecliptic longitude expressed in arcseconds per hour.",
        unit="arcsec/hour",
        canonical_source="longitude_rate_deg_per_day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_human_scale=True,
        visible_in=_ALL,
    ),
    _f(
        "heliocentric_longitude_rate_arcsec_per_hour",
        description="Heliocentric ecliptic longitude rate in arcseconds per hour.",
        unit="arcsec/hour",
        canonical_source="heliocentric_longitude_rate_deg_per_day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_human_scale=True,
        visible_in=_ALL,
    ),
    _f(
        "geocentric_longitude_rate_arcsec_per_hour",
        description="Geocentric ecliptic longitude rate in arcseconds per hour.",
        unit="arcsec/hour",
        canonical_source="geocentric_longitude_rate_deg_per_day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_human_scale=True,
        visible_in=_ALL,
    ),
    _f(
        "latitude_rate_arcsec_per_hour",
        description="Rate of change of ecliptic latitude in arcseconds per hour.",
        unit="arcsec/hour",
        canonical_source="latitude_rate_deg_per_day",
        family="angular_rate",
        category="motion",
        layer="derived",
        is_human_scale=True,
        visible_in=_DEV_ASTRO,
    ),
)

# ── Illumination ─────────────────────────────────────────────────────────────

_ILLUMINATION_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "illumination_fraction",
        description="Fraction of the illuminated disk visible from the observer (0 to 1).",
        unit="fraction",
        family="illumination",
        category="lunar",
        layer="derived",
        is_canonical=True,
    ),
    _f(
        "illumination_percent",
        description="Illuminated fraction expressed as a percentage (0 to 100).",
        unit="%",
        canonical_source="illumination_fraction",
        family="illumination",
        category="lunar",
        layer="derived",
        is_human_scale=True,
        visible_in=_ALL,
    ),
    _f(
        "phase_angle_deg",
        description=(
            "Angular separation between the Sun and Moon measured from Earth."
        ),
        unit="deg",
        family="illumination",
        category="lunar",
        layer="derived",
        is_canonical=True,
        visible_in=_ALL,
    ),
    _f(
        "ascending_node_deg",
        description="Ecliptic longitude of the Moon's ascending node, in degrees.",
        unit="deg",
        family="coordinate",
        category="lunar",
        layer="derived",
        is_canonical=True,
        visible_in=_ALL,
    ),
    _f(
        "descending_node_deg",
        description="Ecliptic longitude of the Moon's descending node, in degrees.",
        unit="deg",
        family="coordinate",
        category="lunar",
        layer="derived",
        is_canonical=True,
        visible_in=_ALL,
    ),
)

# ── Coordinates & motion flags ───────────────────────────────────────────────

_COORDINATE_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "ecliptic_longitude_deg",
        description="Ecliptic longitude in the J2000 ecliptic frame, in degrees.",
        unit="deg",
        family="coordinate",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "ecliptic_latitude_deg",
        description="Ecliptic latitude in the J2000 ecliptic frame, in degrees.",
        unit="deg",
        family="coordinate",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "ra_deg",
        description="Right ascension in degrees.",
        unit="deg",
        family="coordinate",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "dec_deg",
        description="Declination in degrees.",
        unit="deg",
        family="coordinate",
        category="geocentric",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "retrograde",
        description="Whether the body is in apparent retrograde motion (negative longitude rate).",
        unit=None,
        family="motion",
        category="motion",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "direct_motion",
        description="Whether the body is in direct (prograde) apparent motion.",
        unit=None,
        family="motion",
        category="motion",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "station_candidate",
        description="Whether the body is near a station (longitude rate near zero).",
        unit=None,
        family="motion",
        category="motion",
        layer="derived",
        visible_in=_DEV_ASTRO,
    ),
)

# ── Time ───────────────────────────────────────────────────────────────────

_TIME_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "ast_mayan_atomic_s",
        description=(
            "Continuous atomic time coordinate used internally by the COSMOLOGY "
            "engine and CALENDAR system."
        ),
        unit="s",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
        visible_in=_ALL,
    ),
    _f(
        "ast_oracle_time",
        description=(
            "Aevaran calendar date and clock representation derived from the current "
            "Mayan Atomic instant."
        ),
        unit=None,
        family="time",
        category="time",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "julian_date",
        description=(
            "Continuous count of days and fractions of days elapsed since the "
            "beginning of the Julian Period."
        ),
        unit="JD",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
        visible_in=_ALL,
    ),
    _f(
        "jd",
        description="Julian Date (TT-based pipeline JD).",
        unit="JD",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
    ),
    _f(
        "jd_utc",
        description="Julian Date in UTC.",
        unit="JD",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV,
    ),
    _f(
        "jd_tt",
        description="Julian Date in Terrestrial Time (TT).",
        unit="JD",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV,
    ),
    _f(
        "jd_tdb",
        description="Julian Date in Barycentric Dynamical Time (TDB).",
        unit="JD",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV,
    ),
    _f(
        "tt_seconds_since_j2000",
        description="Terrestrial Time seconds elapsed since J2000.0.",
        unit="s",
        family="time",
        category="time",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV,
    ),
    _f(
        "utc_iso",
        description="International civil time standard used as the basis for modern clocks and astronomical timestamps.",
        unit=None,
        family="time",
        category="time",
        layer="direct",
        visible_in=_ALL,
    ),
)

# ── Orientation ────────────────────────────────────────────────────────────

_ORIENTATION_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "obliquity_mean_deg",
        description="Mean obliquity of the ecliptic (IAU 2006), in degrees.",
        unit="deg",
        family="orientation",
        category="orientation",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "obliquity_true_deg",
        description="True obliquity of the ecliptic (mean plus nutation in obliquity), in degrees.",
        unit="deg",
        family="orientation",
        category="orientation",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "nutation_longitude_deg",
        description="Nutation in ecliptic longitude (Δψ), in degrees.",
        unit="deg",
        family="orientation",
        category="orientation",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "nutation_obliquity_deg",
        description="Nutation in obliquity (Δε), in degrees.",
        unit="deg",
        family="orientation",
        category="orientation",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "precession_since_j2000_deg",
        description="Accumulated precession since the J2000.0 epoch, in degrees.",
        unit="deg",
        family="orientation",
        category="orientation",
        layer="direct",
        is_canonical=True,
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "precession_since_mayan_epoch_rad",
        description="Accumulated precession since the Mayan epoch reference, in radians.",
        unit="rad",
        family="orientation",
        category="orientation",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "precession_since_mayan_epoch_deg",
        description="Accumulated precession since the Mayan epoch reference, in degrees.",
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "precession_angle_zeta_arcsec",
        description="IAU 2006 precession angle ζ, in arcseconds.",
        unit="arcsec",
        family="orientation",
        category="orientation",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "precession_angle_z_arcsec",
        description="IAU 2006 precession angle z, in arcseconds.",
        unit="arcsec",
        family="orientation",
        category="orientation",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "precession_angle_theta_arcsec",
        description="IAU 2006 precession angle θ, in arcseconds.",
        unit="arcsec",
        family="orientation",
        category="orientation",
        layer="direct",
        visible_in=_DEV_ASTRO,
    ),
)

_SIDEREAL_FRAME_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "ayanamsha_fagan_bradley_deg",
        description=(
            "Current Fagan–Bradley ayanamsha in degrees — sidereal offset layered on "
            "IAU precession since J2000."
        ),
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "ayanamsha_lahiri_deg",
        description=(
            "Current Lahiri (Chitrapaksha) ayanamsha in degrees — sidereal offset "
            "layered on IAU precession since J2000."
        ),
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "ayanamsha_raman_deg",
        description=(
            "Current Raman ayanamsha in degrees — sidereal offset layered on IAU "
            "precession since J2000."
        ),
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "ayanamsha_krishnamurti_deg",
        description=(
            "Current Krishnamurti (KP) ayanamsha in degrees — sidereal offset layered "
            "on IAU precession since J2000."
        ),
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "ayanamsha_yukteswar_deg",
        description=(
            "Current Yukteswar ayanamsha in degrees — sidereal offset layered on IAU "
            "precession since J2000."
        ),
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "reference_origin",
        description="Traditional anchor defining sidereal zero Aries for a reference frame.",
        unit=None,
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "reference_star",
        description="Star or star-pair associated with a sidereal reference frame tradition.",
        unit=None,
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "reference_epoch_label",
        description="Historical epoch label associated with a sidereal reference convention.",
        unit=None,
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
    _f(
        "current_ayanamsha_deg",
        description=(
            "Current ayanamsha for a sidereal reference frame — tropical minus sidereal "
            "longitude offset at the live epoch."
        ),
        unit="deg",
        family="orientation",
        category="orientation",
        layer="view_model",
        visible_in=_ALL,
    ),
)

# ── Unit metadata descriptors (Phase 17E) ────────────────────────────────────

_UNIT_META_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "unit_family",
        description="Semantic family of the measurement (distance, velocity, angular_rate, etc.).",
        unit=None,
        family="metadata",
        category="validation",
        layer="derived",
        visible_in=_DEV,
    ),
    _f(
        "canonical_unit",
        description="Canonical unit string for the source quantity before human-scale conversion.",
        unit=None,
        family="metadata",
        category="validation",
        layer="derived",
        visible_in=_DEV,
    ),
    _f(
        "derived_units",
        description="List of human-scale unit variants derived from the canonical quantity.",
        unit=None,
        family="metadata",
        category="validation",
        layer="derived",
        visible_in=_DEV,
    ),
)

# ── Lunar & orbital extras ───────────────────────────────────────────────────

_LUNAR_ORBITAL_ENTRIES: tuple[FieldMetadata, ...] = (
    _f(
        "waxing",
        description="Whether the Moon is waxing (phase angle between 0 and 180 degrees).",
        unit=None,
        family="illumination",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "waning",
        description="Whether the Moon is waning (phase angle between 180 and 360 degrees).",
        unit=None,
        family="illumination",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "moon_age_days_approx",
        description="Approximate age of the Moon in synodic days since new moon.",
        unit="days",
        family="illumination",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "perigee_candidate",
        description="Indicator that the Moon is near perigee in its current orbital cycle.",
        unit=None,
        family="illumination",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "apogee_candidate",
        description="Indicator that the Moon is near apogee in its current orbital cycle.",
        unit=None,
        family="illumination",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "elongation_deg",
        description="Angular separation between the Moon and the Sun as seen from Earth (Solar Elongation).",
        unit="deg",
        family="illumination",
        category="lunar",
        layer="derived",
        is_canonical=True,
        visible_in=_ALL,
    ),
    _f(
        "approaching_sun",
        description="Distance from the Sun is currently decreasing.",
        unit=None,
        family="orbital_rate",
        category="orbital",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "receding_from_sun",
        description="Distance from the Sun is currently increasing.",
        unit=None,
        family="orbital_rate",
        category="orbital",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "perihelion_candidate",
        description="Estimated closest approach to the Sun during the current orbital cycle.",
        unit=None,
        family="orbital_rate",
        category="orbital",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "aphelion_candidate",
        description="Estimated farthest separation from the Sun during the current orbital cycle.",
        unit=None,
        family="orbital_rate",
        category="orbital",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "approaching_earth",
        description="Distance from Earth is currently decreasing.",
        unit=None,
        family="orbital_rate",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "receding_from_earth",
        description="Distance from Earth is currently increasing.",
        unit=None,
        family="orbital_rate",
        category="lunar",
        layer="derived",
        visible_in=_ALL,
    ),
    _f(
        "approaching",
        description="Whether heliocentric distance is decreasing (negative distance rate).",
        unit=None,
        family="orbital_rate",
        category="motion",
        layer="derived",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "receding",
        description="Whether heliocentric distance is increasing (positive distance rate).",
        unit=None,
        family="orbital_rate",
        category="motion",
        layer="derived",
        visible_in=_DEV_ASTRO,
    ),
    _f(
        "separation_deg",
        description="Minor-arc angular separation between two bodies in degrees.",
        unit="deg",
        family="angular_separation",
        category="aspects",
        layer="derived",
        is_canonical=True,
        visible_in=_ALL,
    ),
    _f(
        "orb_deg",
        description="Difference between the exact aspect angle and the current separation.",
        unit="deg",
        family="angular_separation",
        category="aspects",
        layer="derived",
        is_canonical=True,
        visible_in=_ALL,
    ),
)

_ASPECT_UI_ENTRIES: tuple[FieldMetadata, ...] = tuple(
    _f(
        field_id,
        description=desc,
        unit=None,
        family="angular_separation",
        category="aspects",
        layer="view_model",
        visible_in=_ALL,
    )
    for field_id, desc in (
        ("aspect_conjunction", "Bodies share nearly the same celestial longitude."),
        ("aspect_opposition", "Bodies are separated by approximately 180°."),
        ("aspect_trine", "Bodies are separated by approximately 120°."),
        ("aspect_square", "Bodies are separated by approximately 90°."),
        ("aspect_sextile", "Bodies are separated by approximately 60°."),
        ("aspect_quincunx", "Bodies are separated by approximately 150°."),
        ("closeness_tight", "Very close to the exact aspect angle."),
        ("closeness_moderate", "Near the exact aspect angle."),
        ("closeness_loose", "Broad alignment with the aspect angle."),
        ("separation", "Angular separation between the two bodies."),
        ("closeness", "Qualitative measure of aspect exactness."),
        (
            "exact",
            "Indicates whether the bodies are currently at or extremely near the exact aspect angle.",
        ),
        (
            "applying",
            "Indicates that the angular separation is moving toward exact alignment.",
        ),
        (
            "separating",
            "Indicates that the bodies are moving away from exact alignment.",
        ),
    )
)

_ALL_ENTRIES: tuple[FieldMetadata, ...] = (
    _DISTANCE_ENTRIES
    + _POSITION_ENTRIES
    + _VELOCITY_ENTRIES
    + _DISTANCE_RATE_ENTRIES
    + _ANGULAR_RATE_ENTRIES
    + _ILLUMINATION_ENTRIES
    + _COORDINATE_ENTRIES
    + _TIME_ENTRIES
    + _ORIENTATION_ENTRIES
    + _SIDEREAL_FRAME_ENTRIES
    + _UNIT_META_ENTRIES
    + _LUNAR_ORBITAL_ENTRIES
    + _ASPECT_UI_ENTRIES
)

_ALL_ENTRY_IDS: frozenset[str] = frozenset(entry.id for entry in _ALL_ENTRIES)

FIELD_REGISTRY: dict[str, FieldMetadata] = {
    entry.id: _finalize_entry(entry) for entry in _ALL_ENTRIES
}

REQUIRED_HUMAN_SCALE_IDS: frozenset[str] = frozenset(
    {
        "distance_km",
        "distance_million_km",
        "x_km",
        "y_km",
        "z_km",
        "velocity_km_per_day",
        "velocity_km_per_s",
        "vx_km_per_day",
        "vy_km_per_day",
        "vz_km_per_day",
        "vx_km_per_s",
        "vy_km_per_s",
        "vz_km_per_s",
        "distance_rate_km_per_day",
        "distance_rate_km_per_s",
        "longitude_rate_arcsec_per_hour",
        "heliocentric_longitude_rate_arcsec_per_hour",
        "geocentric_longitude_rate_arcsec_per_hour",
        "latitude_rate_arcsec_per_hour",
        "illumination_percent",
    }
)

REQUIRED_VISIBILITY_FIELD_IDS: frozenset[str] = REQUIRED_HUMAN_SCALE_IDS | frozenset(
    {"unit_family", "canonical_unit", "derived_units"}
)


def get_field_metadata(field_id: str) -> dict | None:
    """Return metadata dict for field_id, or None if unknown."""
    entry = FIELD_REGISTRY.get(field_id)
    if entry is None:
        return None
    return entry.to_dict()


def has_metadata(field_id: str) -> bool:
    return field_id in FIELD_REGISTRY


def get_all_field_metadata() -> dict[str, dict]:
    """Return the full registry as a JSON-serializable mapping."""
    return {field_id: entry.to_dict() for field_id, entry in FIELD_REGISTRY.items()}


def get_fields_by_family(family: str) -> dict[str, dict]:
    return {
        fid: entry.to_dict()
        for fid, entry in FIELD_REGISTRY.items()
        if entry.family == family
    }


def get_fields_by_category(category: str) -> dict[str, dict]:
    return {
        fid: entry.to_dict()
        for fid, entry in FIELD_REGISTRY.items()
        if entry.category == category
    }


def get_fields_by_platform(platform: str) -> dict[str, dict]:
    return {
        fid: entry.to_dict()
        for fid, entry in FIELD_REGISTRY.items()
        if platform in entry.visible_in
    }
