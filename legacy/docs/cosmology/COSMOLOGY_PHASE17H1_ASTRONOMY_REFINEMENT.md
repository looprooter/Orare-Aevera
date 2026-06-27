# Phase 17H.1 — Astronomy Platform Refinement

**Date:** 2026-06-01  
**Patch:** 17H.1.1 — cleanup (no sun in heliocentric, motion panel removed, λ̇/β̇ labels, earth_orientation)

## Design goal

Astronomy becomes a **concept-based observational model** — organized by what observers care about, not by internal derived-metric buckets.

| Removed | Reason |
|---------|--------|
| `solar_system` | Redundant wrapper around heliocentric distance |
| `orbital` (astronomy only) | Duplicated heliocentric/geocentric physics |

## Resulting structure

```
astronomy = {
  time,
  heliocentric,        // no sun — origin frame
  geocentric,          // apparent_motion (λ̇ / β̇) + motion_state
  lunar,               // enriched metadata
  aspects,
  earth_orientation    // obliquity, nutation
}
```

Motion summary panel removed (rates live in heliocentric/geocentric only).

Developer platform is unchanged — still exposes full `derived` tree.

## Panel changes

### Heliocentric (expanded)

Each body groups:

- `distance` — au, km, million_km
- `position` — au/km components
- `velocity` — scalar + component vectors
- `coordinates` — ecliptic / equatorial
- `distance_rates` — physical orbital change (`km_per_day`, `km_per_s`)
- `angular_rates` — heliocentric longitude rates
- `motion_flags` — approaching/receding sun, perihelion/aphelion candidates

Sources merged: `heliocentric_human`, `orbital`, `motion` (heliocentric rates).

### Geocentric (enriched)

Each body groups:

- `distance`, `position`, `velocity`
- `distance_rates` — **observed** change from Earth (kept alongside heliocentric)
- `angular_rates` — geocentric longitude + latitude rates
- `motion_state` — `retrograde`, `direct_motion`, `station_candidate`

Motion flags moved **out of** motion summary into geocentric (observer-relative phenomena).

### Motion (summary only)

`motion.summary.{planet}.rates` — angular + distance rates for quick scan.  
Does **not** own retrograde/station flags.

### Aspects (new in astronomy)

From `derived.pair_aspects` and `derived.aspects`:

```json
{
  "type": "conjunction",
  "separation": "2.30°",
  "closeness": "tight | moderate | loose",
  "orb_deg": 2.3
}
```

Raw `orb_deg` / `separation_deg` retained for developer; astronomy UI uses formatted projection.

### Lunar (metadata only)

Registry enrichments for tooltips:

- `perigee_candidate` — closest approach in current cycle
- `apogee_candidate` — farthest separation in current cycle
- `elongation_deg` — Sun–Moon separation, 0° new → 180° full

## Display name layer (UI)

`AstroApp/src/lib/astronomyDisplayNames.ts` maps source field IDs to friendly labels and unit badges. Source fields in the view model are **not** renamed.

## Architecture

```
derived metrics (source truth)
        ↓
astronomy_sections.build_astronomy_platform()  ← concept curation only
        ↓
view_model.observatory.astronomy  (phase: "17H.1")
        ↓
AstronomyPlatform.tsx + astronomyDisplayNames.ts
```

## Files

| Area | Path |
|------|------|
| Curation | `COSMOLOGY/output/view_model/astronomy_sections.py` |
| Metadata | `COSMOLOGY/metadata/field_registry.py` |
| UI | `AstroApp/src/components/observatory/AstronomyPlatform.tsx` |
| Labels | `AstroApp/src/lib/astronomyDisplayNames.ts` |

## Tests

- `tests/test_cosmology_phase17h1_astronomy_refinement.py`
- `tests/test_cosmology_phase17h_astronomy_platform.py` (updated)
- `tests/test_cosmology_phase17b_live_output.py` (aspects assertion)

## Next: Phase 17H.2

Astrology platform — geocentric-only symbolic reduction layer on top of this astronomy curation.
