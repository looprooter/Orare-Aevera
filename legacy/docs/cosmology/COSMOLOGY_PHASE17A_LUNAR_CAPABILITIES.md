# COSMOLOGY Phase 17A — Lunar Capabilities

**Status:** READ-ONLY forensic audit  
**Question:** What lunar quantities are computed, exposed, latent, or unavailable?

---

## Summary table

| Quantity | Computed | Exposed in `compute_state` | Serializable | Latent (derivable) | Unavailable |
|----------|----------|---------------------------|--------------|-------------------|-------------|
| Ecliptic longitude λ | ✅ | ✅ | ✅ | — | — |
| Ecliptic latitude β | ✅ | ✅ | ✅ | — | — |
| Geocentric distance | ✅ | ✅ | ✅ | — | — |
| Position vector (x,y,z) | ✅ | ✅ | ✅ | — | — |
| Velocity vector | ❌ | ❌ | ❌ | ⚠️ FD on position | — |
| **Phase angle / elongation** | ✅ | ✅ `lunar_phase_deg` | ✅ | — | — |
| **Illumination %** | ❌ | ❌ | ❌ | ✅ from phase | — |
| **Moon age (days since NM)** | ❌ | ❌ | ❌ | ✅ from NM events or mean D | — |
| **Synodic phase fraction** | ❌ | ❌ | ❌ | ✅ phase/360 or D/360 | — |
| **Waxing/waning state** | ❌ | ❌ | ❌ | ✅ from phase derivative | — |
| **Mean elongation D** | ✅ diagnostics | ❌ | ⚠️ lunar_pipeline | — | — |
| **Ascending/descending nodes** | ✅ | ✅ `lunar_nodes` | ✅ | — | — |
| **Argument of latitude F** | ✅ diagnostics | ❌ | ⚠️ lunar_pipeline | — | — |
| **Argument of perigee ω** | ✅ diagnostics | ❌ | ⚠️ lunar_pipeline | — | — |
| Phase name (8-bin) | ⚠️ Observatory | ❌ | ❌ | ✅ 22.5° bins | — |

---

## Production lunar pipeline

### Moon position

**File:** `COSMOLOGY/astronomy/lunar.py:21–44`

| Step | Module | Output |
|------|--------|--------|
| Time | `time/j2000.julian_century_tt` | T (Julian centuries TT) |
| Position | `meeus_ch47.meeus_geocentric_moon(T)` | λ, β, dist |
| Cartesian | `vectors.spherical_to_cartesian` | Vector3 AU |
| Equatorial | `geometry.ecliptic_to_ra_dec` | RA, Dec |

**Frame:** `MEAN_ECLIPTIC_OF_DATE`, `GEOCENTRIC`, source `MEEUS_LUNAR`.

**Backend hook:** `VSOP87Backend.moon_position` → `lunar_position_enhanced` (`vsop87.py:151–157`).

### Phase angle

**File:** `COSMOLOGY/astronomy/lunar.py:47–50`

```
lunar_phase_deg = normalize_degrees(moon_lon − sun_lon)
```

Stored on `CosmicState.lunar_phase_deg`; recomputed in JSON serialize.

**Range:** [0, 360) — elongation from Sun.

### Lunar nodes

**File:** `COSMOLOGY/astronomy/lunar.py:53–56`

Mean ascending node Ω from `lunar_fundamentals(T).ascending_node_deg`.

---

## Derivable quantities (no engine changes)

### Illumination fraction

Standard approximation from phase angle φ:

```
k = (1 − cos(φ)) / 2     # 0 at New Moon, 1 at Full Moon
illumination_pct = 100 × k
```

**Input:** `state.lunar_phase_deg` (convert to radians).

**Not implemented** in COSMOLOGY or CALENDAR engine layer. UI illumination labels exist in `CALENDAR/specifier/specification.py` (`illumination_label_for_column`) — column-based, not from cosmology.

### Moon age

**Method A (event-based):** Days since last `new_moon` boundary from EVENT_GRAPHS / resolver.

**Method B (mean, approximate):**
```
age_days ≈ (mean_elongation_D / 360) × 29.530588 days
```
**Input:** `lunar_pipeline_diagnostics(t).mean_elongation_deg` — diagnostics only.

### Synodic phase fraction

```
f = lunar_phase_deg / 360.0    # 0 = New, 0.5 = Full
```

### Waxing / waning

```
waxing if 0 < phase < 180 (or d(phase)/dt > 0 across sample)
waning if 180 < phase < 360
```

Requires sequential sampling or comparison with prior instant for boundary case.

### Phase name

**Observatory:** `_moon_phase_name()` in `observatory/runner.py` — 8 phase bins at 45° width.

**CALENDAR:** Quarter labels (`New Moon`, `First Quarter`, etc.) from `lunar_phase` cycle events, not from cosmology directly.

---

## Diagnostics-only lunar fields

**File:** `COSMOLOGY/diagnostics/lunar.py`

`lunar_pipeline_diagnostics(t)` exposes:

| Field | Meeus symbol | Use |
|-------|-------------|-----|
| `mean_longitude_deg` | L' | Audit |
| `mean_elongation_deg` | D | Moon age approx |
| `sun_mean_anomaly_deg` | M | Audit |
| `moon_mean_anomaly_deg` | M' | Audit |
| `argument_of_latitude_deg` | F | Eclipse latitude |
| `ascending_node_deg` | Ω | Node |
| `argument_of_perigee_deg` | ω | Perigee direction |
| `true_longitude_deg` | — | Matches production λ |
| `latitude_deg` | — | Matches production β |
| `distance_au` | — | Matches production r |

**Serialization:** `lunar_pipeline_to_dict()` — Observatory audits, not `/state`.

---

## ELP2000 parallel path (research / validation)

**Files:** `ephemeris/elp2000_full.py`, `ephemeris/elp2000.py`

Full ELP2000 evaluator exists for comparison against Meeus production path. **Not used in `compute_state`.**

`ELP2000Backend.compute_moon_state(t)` — parallel lunar API (`elp2000_full.py`).

---

## Moon velocity gap

| Item | Status |
|------|--------|
| `velocity_au_per_day` on Moon | **None** in production |
| FD derivation possible | ✅ Sample `lunar_position_enhanced(t±dt)` |
| EMB computation expects moon vel | `earth_moon_barycenter.py` handles None |

---

## Frame mixing note

Moon: mean ecliptic **of date**. Sun: ecliptic **J2000**. Phase angle crosses frames — documented in Phase 4+ audits. Small effect on phase/illumination at arcminute level.

---

## Usefulness

| Quantity | COSMOLOGY UI | EVENT_RESOLVER | CALENDAR v2 |
|----------|-------------|----------------|-------------|
| Phase angle | ✅ | ✅ (primary graph) | ✅ |
| Illumination | ✅ derivable | Optional cycle | ✅ night UI |
| Moon age | ✅ derivable | ✅ from NM events | ✅ |
| Nodes | ✅ | ⚠️ not wired | ✅ eclipse prep |
| Distance / perigee | ✅ | ✅ lunar_distance cycle | ✅ |

---

## Key files

| File | Role |
|------|------|
| `astronomy/lunar.py` | Production moon + phase + nodes |
| `astronomy/meeus_ch47.py` | Meeus series evaluation |
| `diagnostics/lunar.py` | Mean elements transparency |
| `core/state.py` | `moon`, `lunar_phase_deg`, `lunar_nodes` |
| `diagnostics/serialize.py` | JSON export |
| `CALENDAR/events/cycles/lunar_phase.py` | Quarter/new/full events |
| `CALENDAR/events/cycles/lunar_distance.py` | Perigee/apogee |
