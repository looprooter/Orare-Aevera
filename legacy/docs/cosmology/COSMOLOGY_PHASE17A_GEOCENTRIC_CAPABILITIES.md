# COSMOLOGY Phase 17A — Geocentric Planet Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** Does the engine compute geocentric longitude, latitude, distance, state vectors, and velocities for Mercury–Neptune?

---

## Summary verdict

| Body | Geocentric λ | Geocentric β | Geocentric r | Geocentric position vector | Geocentric velocity |
|------|-------------|-------------|-------------|---------------------------|---------------------|
| **Sun** | ✅ Computed & exposed | ✅ | ✅ | ✅ | ✅ |
| **Moon** | ✅ Computed & exposed | ✅ | ✅ | ✅ | ❌ Not computed |
| **Mercury** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent (heliocentric vel only) |
| **Venus** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent |
| **Mars** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent |
| **Jupiter** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent |
| **Saturn** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent |
| **Uranus** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent |
| **Neptune** | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent | ⚠️ Latent |

**Production `compute_state()` exposes heliocentric planets only.** Geocentric planet positions exist in an **Observatory-only helper** without velocity or apparent corrections.

---

## Production pipeline (heliocentric)

### Canonical entry

**File:** `COSMOLOGY/ephemeris/planet_pipeline.py`

```
t → julian_date → vsop87_tau(τ)
  → evaluate_vsop87b_lbr(body, t)  → (λ, β, r) in rad, rad, AU
  → position_from_lbr → Vector3 (AU)
  → velocity_au_per_day via central FD (Δt = 60 s)
  → PlanetState → BodyPosition (center=HELOCENTRIC)
```

**Bodies:** `mercury`, `venus`, `mars`, `jupiter`, `saturn`, `uranus`, `neptune`, `earth`  
**Evidence:** `CANONICAL_PLANET_BODIES` (`planet_pipeline.py:48`), `PLANETS` (`utils/constants.py:41–49`).

### Per-planet VSOP87B series

| Planet | L series | B series | R series | Data files |
|--------|----------|----------|----------|------------|
| Mercury | L0–L4 | B0–B3 | R0–R3 | `vsop87_planet_l_data.py`, `vsop87_planet_rb_data.py` |
| Venus | L0–L4 | B0–B3 | R0–R3 | same |
| Mars | L0–L4 | B0–B3 | R0–R3 | same |
| Jupiter | L0–L4 | B0–B3 | R0–R3 | same |
| Saturn | L0–L4 | B0–B3 | R0–R3 | same |
| Uranus | L0–L4 | B0–B3 | R0–R3 | same |
| Neptune | L0–L4 | B0–B3 | R0–R3 | same |

**Implementation level:** `VSOP87B_L0-L4_B0-B3_R0-R3` (`vsop87_series_index.py`).

### What is computed (heliocentric, all 7 planets)

| Quantity | Computed | Exposed in `compute_state` | Evidence |
|----------|----------|---------------------------|----------|
| Ecliptic longitude λ | Yes | Yes (`ecliptic_longitude_deg`) | Derived from Cartesian |
| Ecliptic latitude β | Yes | Yes (`ecliptic_latitude_deg`) | Derived from Cartesian |
| Distance r | Yes | Yes (`distance_au`) | VSOP87B R series |
| Position vector (x,y,z) | Yes | Yes (`position_au`, `state_vector`) | `spherical_to_cartesian` |
| Velocity vector | Yes | Yes (`velocity_au_per_day`) | `planet_velocity.py:23–37` |
| RA/Dec | Yes | Yes | `ecliptic_to_ra_dec` with mean obliquity |

**Frame:** `ECLIPTIC_J2000`, center `HELOCENTRIC`, source `VSOP87B_FULL`.

---

## Sun (geocentric — production)

**File:** `COSMOLOGY/ephemeris/vsop87.py:75–148`

| Quantity | Status | Formula |
|----------|--------|---------|
| Longitude | ✅ Exposed | `−Earth_helio` → spherical λ + aberration correction |
| Latitude | ✅ Exposed | From negated Earth vector |
| Distance | ✅ Exposed | With light-time correction |
| Position vector | ✅ Exposed | Corrected spherical rebuild |
| Velocity | ✅ Exposed | Central FD on `_sun_geocentric_body` |

**Corrections applied (Sun only):** light-time (`geometry.apply_light_time_correction`), aberration on longitude (`geometry.aberration_longitude_deg`).

---

## Moon (geocentric — production)

**File:** `COSMOLOGY/astronomy/lunar.py:21–44`

| Quantity | Status | Notes |
|----------|--------|-------|
| Longitude | ✅ Exposed | Meeus Ch. 47 true longitude |
| Latitude | ✅ Exposed | Meeus latitude series |
| Distance | ✅ Exposed | AU |
| Position vector | ✅ Exposed | Cartesian from spherical |
| Velocity | ❌ Unavailable | `velocity_au_per_day=None` |

**Frame:** `MEAN_ECLIPTIC_OF_DATE` (differs from Sun/planets J2000 frame).

---

## Geocentric planets — Observatory helper (not production)

**File:** `COSMOLOGY/observatory/geocentric_planet.py:16–43`

```python
pos = planet.position_au - earth.position_au
lon, lat, dist = cartesian_to_spherical(pos)
```

| Quantity | Status | Notes |
|----------|--------|-------|
| Longitude | ⚠️ Trivially derivable | Geometric J2000, no aberration/light-time |
| Latitude | ⚠️ Trivially derivable | same |
| Distance | ⚠️ Trivially derivable | same |
| Position vector | ⚠️ Trivially derivable | Vector subtraction |
| Velocity | ❌ Not in helper | Could derive: `v_planet − v_earth` from existing heliocentric velocities |

**Consumer:** `COSMOLOGY/accuracy/report.py:122` — Horizons OBSERVER validation only.

**Classification:** **Latent but derivable** without engine math changes — vector algebra on existing `compute_state` outputs or `geocentric_planet_apparent()`.

---

## External derivation recipe (no engine changes)

Given `state = compute_state(t)`:

```
r_geo = state.planets[body].position_au - state.earth.position_au
λ, β, r = cartesian_to_spherical(r_geo)   # utils/vectors.py
v_geo = state.planets[body].velocity_au_per_day - state.earth.velocity_au_per_day
```

**Utilities available:** `cartesian_to_spherical`, `spherical_to_cartesian` (`utils/vectors.py`), `normalize_degrees` (`utils/math.py`).

**Limitation vs apparent geocentric:** Planets lack Sun's light-time and aberration pipeline. Matching Horizons apparent geocentric would require porting `geometry.apply_light_time_correction` and `aberration_longitude_deg` to planets — **new wiring, not new VSOP math**.

---

## Per-planet classification matrix

| Planet | Heliocentric in `compute_state` | Geocentric exposed | Geocentric derivable (vector diff) | Apparent geocentric (LT+aberration) |
|--------|--------------------------------|--------------------|------------------------------------|-------------------------------------|
| Mercury | ✅ | ❌ | ✅ | ❌ (requires new wiring) |
| Venus | ✅ | ❌ | ✅ | ❌ |
| Mars | ✅ | ❌ | ✅ | ❌ |
| Jupiter | ✅ | ❌ | ✅ | ❌ |
| Saturn | ✅ | ❌ | ✅ | ❌ |
| Uranus | ✅ | ❌ | ✅ | ❌ |
| Neptune | ✅ | ❌ | ✅ | ❌ |

---

## Usefulness assessment

| Use case | Heliocentric sufficient? | Geocentric needed? |
|----------|-------------------------|-------------------|
| CALENDAR retrograde cycles | ✅ Yes (uses heliocentric λ rate) | No |
| CALENDAR planetary aspects (current) | ✅ Uses heliocentric longitudes | No (current design) |
| Traditional geocentric astrology UI | ❌ | Yes — derivable geometrically |
| Horizons-matched apparent positions | ❌ | Yes — needs correction pipeline |
| EVENT_RESOLVER (current cycles) | ✅ | No |

---

## Key source files

| File | Role |
|------|------|
| `ephemeris/planet_pipeline.py` | VSOP87B L/B/R → heliocentric state |
| `ephemeris/planet_velocity.py` | Central FD velocity |
| `ephemeris/vsop87.py` | Backend; Sun geocentric apparent |
| `astronomy/lunar.py` | Moon geocentric |
| `observatory/geocentric_planet.py` | Geometric geocentric planets (validation) |
| `astronomy/geometry.py` | Light-time, aberration (Sun only) |
| `bodies/planets.py` | `all_planets()` aggregator |
| `core/engine.py:38–67` | `compute_state` assembly |
