# Phase 17E.2 — Human-Scale Parity & Completeness

**Date:** 2026-06-01  
**Scope:** Derived Metrics parity fixes only — no engine, CALENDAR, API, or React changes.

---

## Audited Gaps (from Phase 17E.1)

| Gap | Branch | Issue |
|-----|--------|-------|
| A | `orbital.earth` | `longitude_rate_deg_per_day` present; `longitude_rate_arcsec_per_hour` absent |
| B | `heliocentric_human` | Moon missing despite extractable heliocentric state |

Phase 17E.1 confirmed propagation (Derived → View Model → API → Observatory) was already correct. This phase closes generation gaps only.

---

## Deliverable A — Orbital Earth Angular Rate Parity

### Change

`COSMOLOGY/output/derived/human_units.py` — `enrich_orbital_body()`:

1. `append_longitude_rate_fields(out)` — reuses existing helper; no duplicated conversion
2. `append_distance_au_fields(out)`
3. `append_distance_rate_fields(out)`

Longitude enrichment runs first so `unit_family` metadata reflects angular rate when `longitude_rate_deg_per_day` is present (earth only in orbital branch).

### Result

```
orbital.earth
├── longitude_rate_deg_per_day
├── longitude_rate_arcsec_per_hour    ← added
├── distance_au, distance_km, distance_million_km
├── distance_rate_au_per_day, distance_rate_km_per_day, distance_rate_km_per_s
└── unit_family: "angular_rate"
    canonical_unit: "deg/day"
    derived_units: ["arcsec/hour"]
```

Conversion: `longitude_rate_arcsec_per_hour = longitude_rate_deg_per_day × 150` (`DEG_PER_DAY_TO_ARCSEC_PER_HOUR`).

Moon and planetary orbital entries unchanged (no `longitude_rate_deg_per_day` source field).

---

## Deliverable B — Heliocentric Moon Parity

### Derivation (Derived Metrics only)

Inputs from existing pipeline data:

- `direct.earth` — heliocentric position and velocity (AU, ecliptic J2000)
- `geocentric["moon"]` — from `_derive_geocentric_bodies()` before enrichment

Vector sums (pure derived geometry):

```
r_moon_heliocentric = r_earth_heliocentric + r_moon_geocentric
v_moon_heliocentric = v_earth_heliocentric + v_moon_geocentric
```

Ecliptic longitude/latitude from `cartesian_to_spherical(pos_h)`.  
RA/Dec from `ecliptic_to_equatorial(pos_h, obliquity_true)` + `cartesian_to_ra_dec`, using `direct.orientation["obliquity_true_deg"]` (already in Direct Metrics — no new astronomy import).

### Implementation

`COSMOLOGY/output/derived/builder.py`:

- `_derive_heliocentric_moon_body(direct, geocentric)` — builds body dict matching `BodyDirectMetrics` schema
- `build_derived_metrics()` inserts moon into `heliocentric_bodies` before `build_heliocentric_human()`
- `enrich_body_state_dict()` applies standard human-scale enrichment (km distances, Cartesian km, velocity km)

### Traceability fields

| Field | Value |
|-------|-------|
| `method` | `earth_heliocentric_plus_moon_geocentric` |
| `center` | `heliocentric` |
| `source` / `ephemeris_source` | From `direct.moon.ephemeris_source` |

### View Model / UI

No view-model or React changes. `observatory.developer.heliocentric_states` already references `derived.heliocentric_human` by reference — moon appears automatically in Developer Observatory via `ObservatoryDataTree`.

Path verified:

```
view_model → observatory → developer → heliocentric_states → moon
```

---

## Deliverable C — Post-Implementation Parity Audit

Automated verification at `t = J2000 + 12 tropical years`:

| Branch | Distance km | Velocity km | Distance-rate km | Angular-rate arcsec/h | Status |
|--------|-------------|-------------|------------------|----------------------|--------|
| `heliocentric_human` | ✓ all bodies incl. moon | ✓ when speed present | N/A (no rates sub-dict) | N/A | **OK** |
| `geocentric_bodies` | ✓ 9 bodies | ✓ when velocity present | ✓ in `rates` | ✓ in `rates` (+ latitude) | **OK** |
| `lunar` | ✓ | ✓ | ✓ | N/A (no lon rate at top level) | **OK** |
| `motion` | N/A | N/A | ✓ | ✓ helio + geo named fields | **OK** |
| `orbital` | ✓ earth/moon/planets | N/A | ✓ | ✓ earth `longitude_rate_arcsec_per_hour` | **OK** |

### Intentional non-parity (unchanged, by design)

| Location | Note |
|----------|------|
| `motion.*` | No `heliocentric_latitude_rate_arcsec_per_hour` — latitude rate exists only as `deg/day`; geocentric `rates` sub-dict carries latitude arcsec enrichment |
| `lunar` | No Cartesian `position_au` — lunar dict is phase/illumination-centric |
| `heliocentric_human.*` | No `rates` sub-dict — matches direct body snapshot schema |
| `aspects`, `screening` | Angular degrees only — out of human-unit scope |

No new metrics invented beyond closing the two audited gaps.

---

## Files Modified

| File | Change |
|------|--------|
| `COSMOLOGY/output/derived/human_units.py` | `enrich_orbital_body` calls `append_longitude_rate_fields` |
| `COSMOLOGY/output/derived/builder.py` | `_derive_heliocentric_moon_body`, moon inserted into `heliocentric_human` |

## Files Added

| File | Purpose |
|------|---------|
| `tests/test_cosmology_phase17e2_parity.py` | Parity test coverage |
| `docs/COSMOLOGY_PHASE17E2_PARITY_COMPLETION.md` | This document |

---

## Tests

```
tests/test_cosmology_phase17e2_parity.py     — 8 tests (new)
tests/test_cosmology_phase17e_human_scale_units.py — 8 tests (unchanged)
tests/test_cosmology_phase17b_live_output.py — 8 tests (unchanged)
```

**24/24 passed.**

---

## Explicit Confirmations

| Constraint | Status |
|------------|--------|
| CosmicEngine mathematics unchanged | ✓ No core/ephemeris/astronomy/orientation/time edits |
| CALENDAR unchanged | ✓ |
| API endpoints / serializers unchanged | ✓ |
| React / Observatory structure unchanged | ✓ |
| Pipeline architecture unchanged | ✓ CosmicEngine → Direct → Derived → View Model → UI |
| No new astronomy / ephemeris calls | ✓ Moon derived from existing direct + geocentric vectors |

---

## Final `heliocentric_human` Body List

```
earth, jupiter, mars, mercury, moon, neptune, saturn, sun, uranus, venus
```

Moon is first-class with full human-scale enrichment matching all other heliocentric bodies.
