# Phase 17E.1 — View Model Mapping Audit

**Audit type:** Read-only  
**Files:** `COSMOLOGY/output/view_model/observatory_sections.py`, `builder.py`, `serialize.py`

---

## Observatory Developer Sections (`view_model.observatory.developer`)

Built by `_build_developer_platform()` in `observatory_sections.py`.

| Section | Source Path | Direct / Derived | Human Fields Visible? | Notes |
|---------|-------------|------------------|----------------------|-------|
| **Live Time** | `direct.t`, `direct.julian_date`, `direct.tt_seconds_since_j2000`, `direct.time` | Direct | **No** | Time scales and JD only. No distance/velocity enrichment expected. |
| **Diagnostics** | `direct.jd_audit`, `direct.longitude_frames`, `direct.lunar_phase_deg`, `direct.sun/moon` longitudes, `direct.additive` subsets, `direct.lunar_pipeline` | Direct | **No** | Audit/provenance fields. No human-unit pass applied. |
| **Heliocentric States** | `derived.heliocentric_human` | Derived | **Yes — full pass-through** | Reference assignment `heliocentric_states: derived.heliocentric_human`. All body-level km fields preserved. Moon absent (not in derived branch). |
| **Geocentric States** | `derived.geocentric_bodies` | Derived | **Yes — full pass-through** | Reference assignment. All 9 bodies with nested `position_au`, `rates`, `velocity_au_per_day` km fields. |
| **Lunar Metrics** | `derived.lunar` | Derived | **Yes — full pass-through** | Distance, rates, velocity km fields + `illumination_percent` + metadata. |
| **Planetary Motion** | `derived.motion` | Derived | **Yes — full pass-through** | Distance-rate km + angular arcsec/hour fields per planet. No position/distance km at this level. |
| **Aspects & Separations** | `derived.pair_aspects`, `derived.aspects`, `derived.separations` | Derived | **No** | Angular degrees only; derived builder does not enrich aspects. |
| **Eclipse Screening** | `derived.screening` | Derived | **No** | Boolean/degree screening only. |
| **Orbital Metrics** | `derived.orbital` | Derived | **Partial** | `distance_km`, `distance_million_km`, `distance_rate_km_*` present on earth/moon/planets. **`longitude_rate_arcsec_per_hour` absent** on `orbital.earth` despite `longitude_rate_deg_per_day` existing (derived gap, not view-model omission). |
| **Earth Orientation** | `direct.orientation` | Direct | **No** | Polar motion, LOD, nutation — no Phase 17E enrichment. |
| **Barycentric Systems** | `direct.additive` barycentric keys → `propagate_barycentric_human()` | Direct + metadata | **Partial / different schema** | Adds `unit_family`, `canonical_unit`, `derived_units` to existing direct km fields (`distance_from_sun_km`, `distance_from_ssb_km`, `emb_offset_km`). Does **not** produce `distance_km` / `distance_million_km` from AU. |

---

## View Model Top-Level (`build_view_model`)

Separate from Observatory accordion. Serialized under `view_model.*` in API default response but **not** consumed by Observatory screen.

| VM branch | Derived input | Human fields in VM? | Discarded at mapping? |
|-----------|---------------|---------------------|----------------------|
| `meta`, `time` | — / direct | No | N/A |
| `sun`, `moon`, `earth` | `_body_summary(direct.*)` + nested derived | **Partial** | Top-level `distance_au` from direct — **no** `distance_km`. Nested `geocentric` (moon/sun) and `motion` (earth) carry enriched fields when present. |
| `planets.{name}` | `_body_summary(direct)` + `geocentric=derived.geocentric_bodies[name]`, `motion=derived.motion[name]` | **Partial** | Top-level body fields are direct (AU only). **`geocentric` subtree fully enriched.** `motion` subtree has km rate fields when planet in motion dict. |
| `lunar` | `derived.lunar` spread | **Yes** | Full lunar enrichment merged at top level. |
| `motion` | `derived.motion` | **Yes** | Under `motion.planets`. |
| `orbital` | `derived.orbital` | **Partial** | Same gap as derived: no `longitude_rate_arcsec_per_hour` on earth. |
| `aspects`, `screening` | derived | No | Angular/screening only |
| `additive` | direct | No | Raw direct additive |
| `observatory` | `build_observatory_sections` | Per section table above | No filtering in builder |

---

## Serialization (`view_model_to_dict`)

`asdict(ViewModel)` — no key omission, no human-field stripping.

---

## Mapping Verdict

**No view-model layer discards human-scale fields** where derived enrichment exists. Omissions are either:

1. **Intentional section scope** (live_time, diagnostics, aspects, screening, earth_orientation)
2. **Derived-layer gaps** (`orbital.earth.longitude_rate_arcsec_per_hour`, moon absent from `heliocentric_human`)
3. **`_body_summary` design** — top-level planet/body summaries use direct AU fields; enriched data lives in nested `geocentric` / `motion` / `derived` keys

---

## Astronomy / Astrology Platforms

Placeholder shells only (`_build_astronomy_platform`, `_build_astrology_platform`). No human-scale fields exposed.
