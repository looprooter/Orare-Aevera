# Phase 17E.1 — End-to-End Field Lineage

**Audit type:** Read-only trace for representative fields  
**Runtime anchor:** `build_live_output(CosmicEngine(VSOP87Backend()), t)` at J2000 + 12 years

---

## 1. `distance_km`

```
human_units.py :: append_distance_au_fields()
  └─ enrich_geocentric_bodies() in build_derived_metrics()
       └─ derived.geocentric_bodies.moon.distance_km
            └─ observatory_sections.py :: heliocentric_states N/A
            └─ observatory_sections.py :: geocentric_states (= derived.geocentric_bodies)
                 └─ view_model.observatory.developer.geocentric_states.moon.distance_km
                      └─ GET /cosmology/live (default)
                           └─ React: observatory.tsx → platforms.developer.geocentric_states
                                └─ DeveloperPlatform → ObservatoryDataTree
                                     └─ RENDERED (scalar row under moon, when section expanded)
```

**Alternate paths (same field, same producer):**

| Path | VM location | UI section |
|------|-------------|------------|
| `derived.lunar.distance_km` | `developer.lunar_metrics.distance_km` | Lunar Metrics ✓ |
| `derived.orbital.earth.distance_km` | `developer.orbital_metrics.earth.distance_km` | Orbital Metrics ✓ |
| `derived.heliocentric_human.earth.distance_km` | `developer.heliocentric_states.earth.distance_km` | Heliocentric States ✓ |

**Not traced to UI:** `view_model.planets.mars.distance_km` — field does not exist (top-level is direct AU only). Enriched distance is at `view_model.planets.mars.geocentric.distance_km` — not read by Observatory (state discards non-observatory VM).

---

## 2. `velocity_km_per_s`

```
human_units.py :: append_velocity_au_per_day_fields()
  └─ enrich_body_state_dict() via enrich_geocentric_bodies()
       └─ derived.geocentric_bodies.mars.velocity_km_per_s
            └─ view_model.observatory.developer.geocentric_states.mars.velocity_km_per_s
                 └─ GET /cosmology/live
                      └─ React state → ObservatoryDataTree
                           └─ RENDERED (scalar under mars)
```

**Component-level path (nested):**

```
append_velocity_au_per_day_fields() on velocity_au_per_day dict
  └─ derived.geocentric_bodies.mars.velocity_au_per_day.vx_km_per_s
       └─ developer.geocentric_states.mars.velocity_au_per_day.vx_km_per_s
            └─ RENDERED (nested group → scalar)
```

**Also present:**

- `derived.heliocentric_human.{body}.velocity_km_per_s` → Heliocentric States ✓
- `derived.lunar.velocity_km_per_s` → Lunar Metrics ✓

**Guarantee:** Requires `speed_au_per_day` on source body. Omitted when velocity data absent.

---

## 3. `longitude_rate_arcsec_per_hour`

### Path A — Geocentric rates (body snapshot)

```
human_units.py :: append_longitude_rate_fields() via enrich_rates_dict()
  └─ derived.geocentric_bodies.mars.rates.longitude_rate_arcsec_per_hour
       └─ developer.geocentric_states.mars.rates.longitude_rate_arcsec_per_hour
            └─ GET /cosmology/live → React → RENDERED (under rates group)
```

### Path B — Planetary motion

```
human_units.py :: enrich_motion_entry()
  └─ append_longitude_rate_fields() [fallback key: heliocentric_longitude_rate_deg_per_day]
       └─ derived.motion.mars.longitude_rate_arcsec_per_hour
       └─ derived.motion.mars.heliocentric_longitude_rate_arcsec_per_hour
       └─ derived.motion.mars.geocentric_longitude_rate_arcsec_per_hour
            └─ developer.planetary_motion.mars.*
                 └─ GET /cosmology/live → React → RENDERED
```

### Path C — Orbital earth (broken lineage)

```
_derive_orbital() sets orbital.earth.longitude_rate_deg_per_day
  └─ enrich_orbital_body() — does NOT call append_longitude_rate_fields()
       └─ derived.orbital.earth — NO longitude_rate_arcsec_per_hour
            └─ developer.orbital_metrics.earth — field absent
                 └─ NOT RENDERED (never in payload)
```

**Classification:** Path C = **F (never generated)** at orbital branch.

---

## Layer Checkpoint Table

| Layer | `distance_km` | `velocity_km_per_s` | `longitude_rate_arcsec_per_hour` |
|-------|---------------|---------------------|----------------------------------|
| Derived | ✓ geocentric, lunar, orbital, heliocentric | ✓ geocentric, lunar, heliocentric | ✓ geocentric.rates, motion; ✗ orbital.earth |
| View Model (observatory.developer) | ✓ pass-through | ✓ pass-through | ✓ except orbital gap |
| API default JSON | ✓ | ✓ | ✓ (where derived exists) |
| React state | ✓ (in stored subtree) | ✓ | ✓ |
| Observatory UI render | ✓ when section open | ✓ when section open | ✓ when section open |

---

## Metadata Lineage (`unit_family`)

```
human_units.py :: _distance_meta() / setdefault on enriched dicts
  └─ derived.*.unit_family
       └─ view_model (pass-through)
            └─ API JSON
                 └─ ObservatoryDataTree renders as scalar row (not hidden)
```

Same for `canonical_unit` and `derived_units`.
