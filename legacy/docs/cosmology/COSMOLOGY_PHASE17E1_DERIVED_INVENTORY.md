# Phase 17E.1 — Derived Metrics Human-Scale Field Inventory

**Audit type:** Read-only forensic mapping  
**Date:** 2026-06-01  
**Scope:** `COSMOLOGY/output/derived/` — `human_units.py`, `builder.py`, `types.py`, `serialize.py`

---

## Serialization

`derived_metrics_to_dict()` uses `dataclasses.asdict(metrics)` with no field filtering. Every key present on `DerivedMetrics` at build time is serialized when `include_derived=true`.

---

## Producer Function Reference

| Function | File | Role |
|----------|------|------|
| `append_distance_au_fields` | `human_units.py` | `distance_km`, `distance_million_km`, distance metadata |
| `append_position_au_components` | `human_units.py` | `x_km`, `y_km`, `z_km` on position dict |
| `append_velocity_au_per_day_fields` | `human_units.py` | `velocity_km_per_day`, `velocity_km_per_s`, component km fields |
| `append_distance_rate_fields` | `human_units.py` | `distance_rate_km_per_day`, `distance_rate_km_per_s` |
| `append_longitude_rate_fields` | `human_units.py` | `longitude_rate_arcsec_per_hour` (+ named variants) |
| `enrich_rates_dict` | `human_units.py` | rates sub-dict enrichment |
| `enrich_body_state_dict` | `human_units.py` | full body snapshot enrichment |
| `enrich_motion_entry` | `human_units.py` | planetary motion entry enrichment |
| `enrich_orbital_body` | `human_units.py` | orbital body entry enrichment |
| `enrich_lunar_dict` | `human_units.py` | lunar derived dict enrichment |
| `enrich_geocentric_bodies` | `human_units.py` | map over geocentric bodies |
| `enrich_motion` | `human_units.py` | map over motion entries |
| `enrich_orbital` | `human_units.py` | earth/moon/planets orbital branch |
| `build_heliocentric_human` | `human_units.py` | heliocentric inspection branch |
| `propagate_barycentric_human` | `human_units.py` | metadata only on pre-existing km fields (view-model layer) |

`build_derived_metrics()` (`builder.py:526–543`) applies enrichers and returns `DerivedMetrics` with all branches populated.

---

## Field Inventory Table

| Field | Producer | Object Path | Guaranteed? | Notes |
|-------|----------|-------------|-------------|-------|
| `distance_km` | `append_distance_au_fields` | `derived.geocentric_bodies.{body}.distance_km` | When `distance_au` present | All 9 geocentric bodies (sun, moon, 7 planets). In-place mutation via `enrich_geocentric_bodies`. |
| `distance_km` | `append_distance_au_fields` | `derived.heliocentric_human.{body}.distance_km` | When `distance_au` present | Bodies: sun, earth, mercury–neptune. **Moon excluded** from `heliocentric_human` (`_heliocentric_body_dicts` omits moon). |
| `distance_km` | `append_distance_au_fields` | `derived.lunar.distance_km` | When `distance_au` present | From `direct.moon.distance_au` in `_derive_lunar`. |
| `distance_km` | `append_distance_au_fields` | `derived.orbital.earth.distance_km` | When `distance_au` present | Via `enrich_orbital_body`. |
| `distance_km` | `append_distance_au_fields` | `derived.orbital.moon.distance_km` | When `distance_au` present | Same. |
| `distance_km` | `append_distance_au_fields` | `derived.orbital.planets.{planet}.distance_km` | When `distance_au` present | Same for all 7 planets. |
| `distance_million_km` | `append_distance_au_fields` | `derived.geocentric_bodies.{body}.distance_million_km` | When `distance_au` present | `distance_km / 1e6`. |
| `distance_million_km` | `append_distance_au_fields` | `derived.heliocentric_human.{body}.distance_million_km` | When `distance_au` present | Moon not in branch. |
| `distance_million_km` | `append_distance_au_fields` | `derived.lunar.distance_million_km` | When `distance_au` present | |
| `distance_million_km` | `append_distance_au_fields` | `derived.orbital.{earth\|moon\|planets.*}.distance_million_km` | When `distance_au` present | |
| `x_km` | `append_position_au_components` | `derived.geocentric_bodies.{body}.position_au.x_km` | When `position_au.x` exists | Nested under `position_au`. |
| `x_km` | `append_position_au_components` | `derived.heliocentric_human.{body}.position_au.x_km` | When `position_au.x` exists | Moon not in branch. |
| `y_km` | `append_position_au_components` | `*.position_au.y_km` | When `position_au.y` exists | Same paths as `x_km`. |
| `z_km` | `append_position_au_components` | `*.position_au.z_km` | When `position_au.z` exists | Same paths as `x_km`. |
| `velocity_km_per_day` | `append_velocity_au_per_day_fields` | `derived.geocentric_bodies.{body}.velocity_km_per_day` | When `speed_au_per_day` present | Optional at body level. |
| `velocity_km_per_day` | `append_velocity_au_per_day_fields` | `derived.heliocentric_human.{body}.velocity_km_per_day` | When `speed_au_per_day` present | |
| `velocity_km_per_day` | `append_velocity_au_per_day_fields` | `derived.lunar.velocity_km_per_day` | When `speed_au_per_day` present | |
| `velocity_km_per_s` | `append_velocity_au_per_day_fields` | `derived.geocentric_bodies.{body}.velocity_km_per_s` | When `speed_au_per_day` present | Runtime verified: mars, moon, sun geocentric. |
| `velocity_km_per_s` | `append_velocity_au_per_day_fields` | `derived.heliocentric_human.{body}.velocity_km_per_s` | When `speed_au_per_day` present | |
| `velocity_km_per_s` | `append_velocity_au_per_day_fields` | `derived.lunar.velocity_km_per_s` | When `speed_au_per_day` present | |
| `vx_km_per_day` | `append_velocity_au_per_day_fields` | `*.velocity_au_per_day.vx_km_per_day` | When `velocity_au_per_day.x` exists | Nested under velocity dict. |
| `vy_km_per_day` | `append_velocity_au_per_day_fields` | `*.velocity_au_per_day.vy_km_per_day` | When `velocity_au_per_day.y` exists | |
| `vz_km_per_day` | `append_velocity_au_per_day_fields` | `*.velocity_au_per_day.vz_km_per_day` | When `velocity_au_per_day.z` exists | |
| `vx_km_per_s` | `append_velocity_au_per_day_fields` | `*.velocity_au_per_day.vx_km_per_s` | When `velocity_au_per_day.x` exists | |
| `vy_km_per_s` | `append_velocity_au_per_day_fields` | `*.velocity_au_per_day.vy_km_per_s` | When `velocity_au_per_day.y` exists | |
| `vz_km_per_s` | `append_velocity_au_per_day_fields` | `*.velocity_au_per_day.vz_km_per_s` | When `velocity_au_per_day.z` exists | |
| `distance_rate_km_per_day` | `append_distance_rate_fields` | `derived.geocentric_bodies.{body}.rates.distance_rate_km_per_day` | When `rates.distance_rate_au_per_day` present | Via `enrich_rates_dict`. |
| `distance_rate_km_per_day` | `append_distance_rate_fields` | `derived.lunar.distance_rate_km_per_day` | When `distance_rate_au_per_day` present | From moon geocentric rates. |
| `distance_rate_km_per_day` | `append_distance_rate_fields` | `derived.motion.{planet}.distance_rate_km_per_day` | When `heliocentric_distance_rate_au_per_day` present | Key remapped in `enrich_motion_entry`. |
| `distance_rate_km_per_day` | `append_distance_rate_fields` | `derived.orbital.{earth\|moon\|planets.*}.distance_rate_km_per_day` | When `distance_rate_au_per_day` present | |
| `distance_rate_km_per_s` | `append_distance_rate_fields` | Same branches as `distance_rate_km_per_day` | Same preconditions | |
| `longitude_rate_arcsec_per_hour` | `append_longitude_rate_fields` | `derived.geocentric_bodies.{body}.rates.longitude_rate_arcsec_per_hour` | When `rates.longitude_rate_deg_per_day` present | |
| `longitude_rate_arcsec_per_hour` | `append_longitude_rate_fields` | `derived.motion.{planet}.longitude_rate_arcsec_per_hour` | When `heliocentric_longitude_rate_deg_per_day` present | Fallback key logic at `human_units.py:117–118`. |
| `longitude_rate_arcsec_per_hour` | — | `derived.orbital.earth` | **Not generated** | `longitude_rate_deg_per_day` exists but `enrich_orbital_body` does not call `append_longitude_rate_fields`. |
| `heliocentric_longitude_rate_arcsec_per_hour` | `append_longitude_rate_fields` | `derived.motion.{planet}.heliocentric_longitude_rate_arcsec_per_hour` | When heliocentric lon rate present | Explicit named field. |
| `geocentric_longitude_rate_arcsec_per_hour` | `append_longitude_rate_fields` | `derived.motion.{planet}.geocentric_longitude_rate_arcsec_per_hour` | When geocentric lon rate present | |
| `latitude_rate_arcsec_per_hour` | `enrich_rates_dict` | `derived.geocentric_bodies.{body}.rates.latitude_rate_arcsec_per_hour` | When `latitude_rate_deg_per_day` present | **Not** in audit field list but related; generated in rates only. |
| `unit_family` | Various `_meta()` / `setdefault` | Body-level, `position_au`, `velocity_au_per_day`, `rates`, motion, orbital | When parent enrichment runs | `setdefault` — does not overwrite existing. |
| `canonical_unit` | Same | Same nested locations | When parent enrichment runs | |
| `derived_units` | Same | Same nested locations | When parent enrichment runs | List value. |

---

## `build_derived_metrics()` Return Attachment

| `DerivedMetrics` field | Enrichment applied | Human-scale fields |
|------------------------|-------------------|-------------------|
| `geocentric_bodies` | `enrich_geocentric_bodies(_derive_geocentric_bodies(...))` | Full body enrichment in-place |
| `motion` | `enrich_motion(_derive_motion(...))` | Distance rates + angular rates |
| `lunar` | `enrich_lunar_dict(_derive_lunar(...))` | Distance, rates, velocity, illumination |
| `orbital` | `enrich_orbital(_derive_orbital(...))` | Distance + distance rates only |
| `heliocentric_human` | `build_heliocentric_human(_heliocentric_body_dicts(...))` | New dict; deep copy per body |
| `aspects` | None | No human-scale fields |
| `pair_aspects` | None | No human-scale fields |
| `separations` | None | No human-scale fields |
| `screening` | None | No human-scale fields |

---

## Branches With No Phase 17E Fields

- `aspects`, `pair_aspects`, `separations` — angular degrees only
- `screening` — eclipse screening booleans and degree separations
- `propagate_barycentric_human` — **not** called in `build_derived_metrics()`; runs in view model only. Adds metadata to direct-sourced km fields (`distance_from_sun_km`, `distance_from_ssb_km`, `emb_offset_km`), not the `distance_km` family.

---

## Runtime Evidence

Inspected at `t = J2000 + 12 tropical years` via `build_live_output(CosmicEngine(VSOP87Backend()), t)`:

- `derived.geocentric_bodies.moon.distance_km` → **present**
- `derived.heliocentric_human.earth.position_au.x_km` → **present**
- `derived.motion.mars.heliocentric_longitude_rate_arcsec_per_hour` → **present**
- `derived.orbital.earth.longitude_rate_deg_per_day` → present; `longitude_rate_arcsec_per_hour` → **absent**
- `derived.heliocentric_human` keys → `sun, earth, mercury…neptune` (no `moon`)

Total distinct human-scale paths under derived sample: **597** (automated tree walk).
