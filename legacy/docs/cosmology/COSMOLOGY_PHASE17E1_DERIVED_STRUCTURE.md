# Phase 17E.1 — Derived Metrics Runtime Structure

**Audit type:** Read-only  
**Producer:** `build_derived_metrics(direct)` → `DerivedMetrics` → `derived_metrics_to_dict()` via `asdict`

---

## Top-Level `DerivedMetrics` Keys

```
DerivedMetrics
├── geocentric_bodies: dict[str, body_dict]
├── motion: dict[str, motion_dict]          # planets only (7)
├── lunar: dict
├── aspects: list[dict]
├── pair_aspects: list[dict]
├── orbital: dict
├── screening: dict
├── heliocentric_human: dict[str, body_dict]
└── separations: list[dict]
```

Serialized root: `{ "layer": "derived_metrics", ...asdict }`

---

## `heliocentric_human`

**Source:** `build_heliocentric_human(_heliocentric_body_dicts(direct))`  
**Bodies:** `sun`, `earth`, `mercury`, `venus`, `mars`, `jupiter`, `saturn`, `uranus`, `neptune`  
**Excluded:** `moon`

Per-body shape (enriched `BodyDirectMetrics` asdict):

```
heliocentric_human.{name}
├── name, ecliptic_longitude_deg, ecliptic_latitude_deg, ra_deg, dec_deg
├── distance_au
├── distance_km                    ← human
├── distance_million_km            ← human
├── unit_family, canonical_unit, derived_units  ← metadata
├── position_au
│   ├── x, y, z
│   ├── x_km, y_km, z_km         ← human
│   └── unit_family, canonical_unit, derived_units
├── velocity_au_per_day
│   ├── x, y, z
│   ├── vx_km_per_s, vy_km_per_s, vz_km_per_s   ← human
│   ├── vx_km_per_day, vy_km_per_day, vz_km_per_day
│   └── unit_family, canonical_unit, derived_units
├── speed_au_per_day
├── velocity_km_per_day            ← human (when speed present)
├── velocity_km_per_s                ← human
├── frame, center, ephemeris_source
└── (no rates sub-dict — direct bodies lack rates)
```

---

## `geocentric_bodies`

**Source:** `_derive_geocentric_bodies` → `enrich_geocentric_bodies`  
**Bodies:** `sun`, `moon`, mercury–neptune

Per-body shape:

```
geocentric_bodies.{name}
├── ecliptic_longitude_deg, ecliptic_latitude_deg
├── distance_au
├── distance_km, distance_million_km
├── unit_family, canonical_unit, derived_units
├── position_au { x, y, z, x_km, y_km, z_km, metadata }
├── velocity_au_per_day { x, y, z, vx_*, vy_*, vz_*, metadata }
├── speed_au_per_day
├── velocity_km_per_day, velocity_km_per_s
├── frame, center, source, method
├── rates
│   ├── longitude_rate_deg_per_day, latitude_rate_deg_per_day
│   ├── distance_rate_au_per_day
│   ├── longitude_rate_arcsec_per_hour      ← human
│   ├── latitude_rate_arcsec_per_hour     ← human (related)
│   ├── distance_rate_km_per_day, distance_rate_km_per_s
│   └── unit_family, canonical_unit, derived_units
├── separation_from_sun_deg, separation_from_moon_deg
├── direct_motion, retrograde, station_candidate
```

---

## `lunar`

**Source:** `_derive_lunar` → `enrich_lunar_dict`

```
lunar
├── phase_angle_deg, illumination_fraction, illumination_percent
├── unit_family, canonical_unit, derived_units  (illumination metadata)
├── phase_fraction, elongation_deg, waxing, waning
├── moon_age_days_approx, synodic_month_days
├── ascending_node_deg, descending_node_deg
├── velocity_au_per_day { x,y,z + km components + metadata }
├── speed_au_per_day
├── velocity_km_per_day, velocity_km_per_s
├── distance_au
├── distance_km, distance_million_km
├── distance_rate_au_per_day
├── distance_rate_km_per_day, distance_rate_km_per_s
├── perigee_candidate, apogee_candidate
└── pipeline
```

No `position_au` / Cartesian km at lunar top level.

---

## `motion`

**Source:** `_derive_motion` → `enrich_motion`  
**Keys:** 7 planets only (skipped when velocity or lon rate unavailable)

```
motion.{planet}
├── heliocentric_longitude_rate_deg_per_day
├── heliocentric_latitude_rate_deg_per_day
├── heliocentric_distance_rate_au_per_day
├── geocentric_longitude_rate_deg_per_day
├── distance_rate_km_per_day, distance_rate_km_per_s    ← human
├── longitude_rate_arcsec_per_hour                      ← human
├── heliocentric_longitude_rate_arcsec_per_hour         ← human
├── geocentric_longitude_rate_arcsec_per_hour           ← human (when geo rate exists)
├── unit_family, canonical_unit, derived_units
├── retrograde, direct_motion, station_candidate
├── approaching, receding
```

No distance_km, position, or velocity km fields at motion level.

---

## `orbital`

**Source:** `_derive_orbital` → `enrich_orbital`

```
orbital
├── earth
│   ├── distance_au, distance_km, distance_million_km
│   ├── distance_rate_au_per_day, distance_rate_km_per_day, distance_rate_km_per_s
│   ├── longitude_rate_deg_per_day          (canonical only — no arcsec/hour)
│   ├── approaching_sun, receding_from_sun, perihelion_candidate, aphelion_candidate
│   └── unit_family, canonical_unit, derived_units
├── moon
│   ├── distance_au, distance_km, distance_million_km
│   ├── distance_rate_* (au + km)
│   ├── approaching_earth, receding_from_earth, perigee/apogee candidates
│   └── metadata
└── planets.{planet}
    ├── distance_au, distance_km, distance_million_km
    ├── distance_rate_* (au + km)
    ├── approaching_sun, receding_from_sun, perihelion/aphelion candidates
    └── metadata
```

---

## `aspects` / `pair_aspects` / `separations`

Angular-only records. No human-scale unit fields.

Example `pair_aspects[i]`:
```
{ body_a, body_b, separation_deg, signed_elongation_deg,
  nearest_aspect, nearest_target_deg, orb_deg, residual_deg,
  exact, applying, separating }
```

---

## `screening`

```
screening
├── syzygy { new_moon_approx, full_moon_approx, phase_angle_deg, sun_moon_separation_deg }
├── nodes { ascending_deg, descending_deg, moon_longitude_deg, orb_* }
└── eclipse_screening { solar_eclipse_candidate, lunar_eclipse_candidate,
                       moon_latitude_abs_deg, moon_latitude_deg, note }
```

No human-scale fields.

---

## Attachment Summary

| Branch | In-place? | Returned from `build_derived_metrics()`? |
|--------|-----------|------------------------------------------|
| `geocentric_bodies` | Yes (new dict per body via deepcopy) | Yes |
| `motion` | Yes (shallow copy per entry) | Yes |
| `lunar` | Yes (shallow copy) | Yes |
| `orbital` | Yes | Yes |
| `heliocentric_human` | New branch (deepcopy per body) | Yes |
| `aspects` / `pair_aspects` / `separations` / `screening` | N/A | Yes, unchanged |
