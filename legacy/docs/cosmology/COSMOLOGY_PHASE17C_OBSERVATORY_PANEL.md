# COSMOLOGY Phase 17C — Observatory Panel

**Status:** Implemented  
**Scope:** UI + output/view-model layers only

---

## Observatory tab (AstroApp)

New tab **Observatory** (`src/app/observatory.tsx`) consumes **`view_model.observatory`** from `GET /cosmology/live` only.

- Collapsible accordion sections (11 panels)
- Default open: Live Time, Lunar Metrics, Planetary Motion
- Recursive data tree — no astronomy math in React
- 5s refresh timer in UI only

---

## View Model extension

`COSMOLOGY/output/view_model/observatory_sections.py` groups Direct + Derived fields into:

| Section | Source |
|---------|--------|
| `live_time` | Direct time scales + update timestamp |
| `diagnostics` | JD audit, metadata, velocity provenance, lunar pipeline |
| `heliocentric_states` | Sun, Earth, all planets (full direct fields) |
| `geocentric_states` | Derived geocentric bodies (sun, moon, planets) |
| `lunar_metrics` | Derived lunar block |
| `planetary_motion` | Derived motion block |
| `aspects_and_separations` | 36 pair aspects + 180 major-aspect rows + separations |
| `eclipse_screening` | Derived screening |
| `orbital_metrics` | Earth, Moon, planet orbital derivatives |
| `earth_orientation` | Direct orientation |
| `barycentric_systems` | Direct additive APIs |

---

## Derived Metrics extensions (Phase 17C)

- Full **geocentric_bodies** with rates, retrograde, station, Sun/Moon separations
- **pair_aspects**: all C(9,2) body pairs with nearest major aspect, orb, applying/separating (1-day longitude projection — no engine calls)
- **aspects**: all pairs × 5 major aspects
- **orbital.planets**: per-planet distance derivatives
- Velocity provenance in Direct additive metadata

No CALENDAR imports. No engine changes.

---

## Architecture preserved

```
CosmicEngine → Direct Metrics → Derived Metrics → View Model → Observatory UI
```

CALENDAR pipeline untouched.
