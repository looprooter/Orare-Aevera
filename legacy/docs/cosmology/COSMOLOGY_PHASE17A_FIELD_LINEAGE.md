# COSMOLOGY Phase 17A — Field Lineage

**Status:** READ-ONLY forensic audit  
**Purpose:** Trace every `CosmicState` field from producer module → storage → serialization → consumer.

---

## Lineage notation

```
Producer → CosmicState.field → Serialization key → Consumer
```

---

## Time axis

### `t`

| Stage | Location |
|-------|----------|
| **Input** | Caller (CALENDAR resolver, API query, tests) |
| **Storage** | `CosmicState.t` (`core/state.py:25`) |
| **Serialization** | `cosmic_state_to_dict["t"]` |
| **Consumers** | CALENDAR `EventResolver.state_at(t)`, API clients, `jd_audit.elapsed_seconds` |

**Units:** seconds since Mayan Epoch (`COSMOLOGY/time/atomic_time.py`, `MAYAN_EPOCH`).

---

### `time` (TimeScales)

| Stage | Location |
|-------|----------|
| **Producer** | `time/scales.py:compute_time_scales(t)` |
| **Inputs** | `atomic_time.mayan_epoch_to_datetime`, `julian_date.julian_date`, `leap_seconds.tai_minus_utc_seconds` |
| **Storage** | `CosmicState.time` |
| **Serialization** | `time{t_atomic, t_utc, t_tai, t_tt, t_tdb, jd*, iso*, offsets}` |
| **Consumers** | Diagnostics explain layer; Observatory audit timestamps; not read by CALENDAR event resolver directly |

---

### `julian_date`

| Stage | Location |
|-------|----------|
| **Producer** | `times.jd` from `compute_time_scales` |
| **Storage** | `CosmicState.julian_date` (`core/state.py:34`) |
| **Serialization** | top-level `julian_date` + `time.jd` |
| **Consumers** | VSOP87 τ evaluation uses internal JD path via `t`, not this field directly |

---

## Sun (`BodyPosition`, geocentric)

| Stage | Location |
|-------|----------|
| **Producer chain** | `VSOP87Backend.sun_position` → `_sun_geocentric_body` (`ephemeris/vsop87.py:75–148`) |
| **Math** | Earth heliocentric VSOP87B → negate vector → light-time (`geometry.apply_light_time_correction`) → aberration on λ (`geometry.aberration_longitude_deg`) → attach velocity via central FD (`planet_velocity.py`) |
| **Frame** | `ECLIPTIC_J2000`, `ReferenceCenter.GEOCENTRIC` |
| **Storage** | `CosmicState.sun` |
| **Serialization** | `sun{name, ecliptic_*, distance_au, ra_deg, dec_deg, state_vector, frame, center, ephemeris_source, metadata}` |
| **Consumers** | CALENDAR seasonal/solar_zodiac (`sun.ecliptic_longitude_deg`); aspect cycles involving sun; phase angle via moon−sun |

---

## Moon (`BodyPosition`, geocentric)

| Stage | Location |
|-------|----------|
| **Producer** | `lunar_position_enhanced(t)` (`astronomy/lunar.py:21–44`) |
| **Math** | Meeus Ch. 47 (`meeus_ch47.meeus_geocentric_moon`) → spherical → Cartesian |
| **Frame** | `MEAN_ECLIPTIC_OF_DATE`, `GEOCENTRIC` |
| **Velocity** | **Not attached** — `velocity_au_per_day=None` |
| **Storage** | `CosmicState.moon` |
| **Serialization** | `moon{...}` same schema as sun |
| **Consumers** | CALENDAR lunar_distance (distance_au); aspect moon–sun; phase via `lunar_phase_deg` |

---

## Earth (`BodyPosition`, heliocentric)

| Stage | Location |
|-------|----------|
| **Producer** | `compute_planet_state("earth")` → `compute_vsop87b_planet_state` (`ephemeris/planet_pipeline.py`) |
| **Math** | VSOP87B Earth L/B/R series (`vsop87_data.py`) + central FD velocity |
| **Frame** | `ECLIPTIC_J2000`, `HELOCENTRIC` |
| **Storage** | `CosmicState.earth` |
| **Serialization** | `earth{...}` |
| **Consumers** | CALENDAR `earth_orbital_distance` (perihelion/aphelion on `earth.distance_au`); implicit in Sun geocentric (negated Earth) |

---

## Planets (`Dict[str, BodyPosition]`, heliocentric)

| Stage | Location |
|-------|----------|
| **Producer** | `bodies/planets.py:all_planets` → `engine.compute_planet_state(p)` for each of `PLANETS` |
| **Bodies** | mercury, venus, mars, jupiter, saturn, uranus, neptune (`utils/constants.py:41–49`) |
| **Math** | `evaluate_vsop87b_lbr` → `position_from_lbr` → `velocity_au_per_day` (60 s central FD) |
| **Frame** | `ECLIPTIC_J2000`, `HELOCENTRIC`, source `VSOP87B_FULL` |
| **Storage** | `CosmicState.planets[name]` |
| **Serialization** | `planets.{name}{...}` |
| **Consumers** | CALENDAR retrograde (longitude rate from position+velocity); planetary aspects (ecliptic longitudes) |

---

## `lunar_phase_deg`

| Stage | Location |
|-------|----------|
| **Producer** | `lunar_phase_angle(t, backend)` (`astronomy/lunar.py:47–50`) |
| **Formula** | `normalize_degrees(moon.ecliptic_longitude_deg − sun.ecliptic_longitude_deg)` |
| **Storage** | `CosmicState.lunar_phase_deg` |
| **Serialization** | Recomputed in `serialize.py:51–53` as `lunar_phase_deg` + `phase_audit` |
| **Consumers** | CALENDAR `lunar_phase` cycle (`boundary_conditions._lunar_elongation`) |

**Frame caveat:** Moon is mean ecliptic of date; Sun is J2000 ecliptic — mixed frame for phase angle.

---

## `lunar_nodes`

| Stage | Location |
|-------|----------|
| **Producer** | `lunar_nodes(t)` (`astronomy/lunar.py:53–56`) |
| **Formula** | Mean ascending node Ω from `lunar_fundamentals(T).ascending_node_deg`; descending = Ω + 180° |
| **Storage** | `CosmicState.lunar_nodes` as `(asc, desc)` |
| **Serialization** | `lunar_nodes{ascending_deg, descending_deg, frame}` |
| **Consumers** | **None in CALENDAR production graphs** (primary graphs: solar_zodiac, seasonal, lunar_phase only). Available for future eclipse/node logic. |

---

## `orientation` (EarthOrientation)

| Stage | Location |
|-------|----------|
| **Producers** | `precession_angle`, `iau2000b_nutation`, `mean_obliquity_deg`, `true_obliquity_deg`, `iau2006_precession_angles` |
| **Storage** | `CosmicState.orientation` |
| **Serialization** | `orientation{precession_rad, precession_since_j2000_deg, nutation_*, obliquity_*, models}` |
| **Derived in serialize** | `longitude_frames.ayanamsha_deg`, sidereal sun/moon longitudes |
| **Consumers** | Diagnostics/UI sidereal display; not used by CALENDAR event resolver for primary cycles |

---

## StateVector lineage (outside CosmicState)

```
VSOP87B heliocentric positions + DE441 mass ratios
  → solar_system_barycenter.compute_solar_system_barycenter
  → SolarSystemBarycenterState / BodyReferenceStates
  → StateVector.as_dict()
  → emb_validation, barycentric_report, observatory audits
```

```
Geocentric Moon + heliocentric Earth
  → earth_moon_barycenter.compute_emb_at_time
  → StateVector (EMB)
  → compute_earth_reference_states → EarthReferenceStates.as_dict()
```

These paths are **additive Phase 10/12 APIs** on `CosmicEngine`, not part of `compute_state()`.

---

## Serialization-only derived fields

| JSON field | Derived from | Module |
|------------|--------------|--------|
| `longitude_frames.sun.sidereal_deg` | sun tropical − ayanamsha | `serialize.py:104–105` |
| `longitude_frames.moon.sidereal_deg` | moon tropical − ayanamsha | `serialize.py:108–109` |
| `phase_audit` | sun/moon longitudes | `serialize.py:88–94` |
| `jd_audit.delta_seconds` | elapsed_days×86400 − t | `serialize.py:127–134` |
| `body.metadata[]` | quantity annotations | `metadata.py:body_quantity_metadata` |

---

## CALENDAR event resolver field map

**File:** `CALENDAR/events/resolver/boundary_conditions.py`

| Cycle kind | CosmicState path |
|------------|------------------|
| `SOLAR_ZODIAC`, `SEASONAL` | `sun.ecliptic_longitude_deg` |
| `LUNAR_PHASE` | `lunar_phase_deg` |
| `PLANETARY_ASPECT` | `_body_longitude(state, body_a/b)` |
| `PLANETARY_RETROGRADE` | `planets[body].position_au`, `velocity_au_per_day` |
| `EARTH_ORBITAL_DISTANCE` | `earth.distance_au` |
| `LUNAR_DISTANCE` | `moon.distance_au` |
| `SOLAR_ACTIVITY` | **Not cosmology** — analytic sin proxy |

**Single integration point:** `default_state_fn()` → `COSMOLOGY.compute_state(t)` (`events/resolver/resolver.py`).

---

## Diagnostics-only lineage (not in CosmicState)

| Diagnostic field | Producer | Output |
|------------------|----------|--------|
| `mean_elongation_deg` (D) | `meeus_ch47.lunar_fundamentals` | `lunar_pipeline_diagnostics` |
| `argument_of_latitude_deg` (F) | same | same |
| `argument_of_perigee_deg` (ω) | same | same |
| SSB offset | `compute_ssb` | `barycentric_report_dict` |
| Horizons crosscheck deltas | `observatory/crosscheck.py` | audit JSON |
