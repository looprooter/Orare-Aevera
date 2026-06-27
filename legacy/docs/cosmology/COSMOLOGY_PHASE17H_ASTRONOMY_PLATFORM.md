# Phase 17H — Astronomy Platform Curation (v1)

**Date:** 2026-06-01

## Philosophy

Astronomy is a scientifically complete, human-readable, non-debug view — same pipeline data, different curation.

## Architecture

```
derived metrics (source truth)
        ↓
astronomy_sections.build_astronomy_platform()  ← selection only
        ↓
view_model.observatory.astronomy
        ↓
AstronomyPlatform.tsx (structured UI + ℹ tooltips)
```

Developer platform unchanged.

## Curated sections

| Section | Source | Notes |
|---------|--------|-------|
| `time` | direct time subset | utc_iso, julian_date, tt_seconds_since_j2000, ast_mayan_atomic_s |
| `solar_system` | heliocentric summary | distance_au/km/million_km per body |
| `heliocentric` | `derived.heliocentric_human` | All 10 bodies incl. moon |
| `geocentric` | `derived.geocentric_bodies` | 9 bodies (observer-centered; no earth entry) |
| `lunar` | `derived.lunar` | Phase, illumination, distance, motion, rates |
| `orbital` | `derived.orbital` | Earth/moon/planets simplified subset |
| `motion` | `derived.motion` | Angular + radial rates, retrograde flags |

## Excluded

- Diagnostics, jd_audit, additive, screening, aspects
- `unit_family`, `canonical_unit`, `derived_units`
- Frame/source/method/state_vector noise

## UI rules

- No metadata collapsible nodes
- Literal field IDs + inline units
- ℹ icon → Phase 17G tooltip (short_description, interpretation, examples, related_fields)
- Structured grouping (not raw JSON tree)

## Files

- `COSMOLOGY/output/view_model/astronomy_sections.py`
- `AstroApp/src/components/observatory/AstronomyPlatform.tsx`
- `AstroApp/src/components/observatory/AstronomyFieldRow.tsx`
- `AstroApp/src/components/metadata/FieldInfoIcon.tsx`
- `AstroApp/src/components/metadata/FieldTooltipPanel.tsx`

## Tests

`tests/test_cosmology_phase17h_astronomy_platform.py`
