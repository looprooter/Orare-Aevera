# Phase 17E.1 — Human-Scale Propagation Summary

**Audit type:** Read-only classification  
**Legend:**

| Code | Meaning |
|------|---------|
| **A** | Fully exposed — Derived → View Model → API → UI |
| **B** | Backend only — in API payload but not rendered in target UI |
| **C** | View Model omission — derived exists, mapping absent |
| **D** | Serialization omission — present pre-serialize, lost after |
| **E** | React omission — in payload, UI does not display |
| **F** | Never generated — expected field absent in derived |

**Primary UI:** Developer Observatory (`observatory.tsx` + `ObservatoryDataTree`)  
**Secondary UI:** Cosmology tab (`index.tsx`) — noted where different

---

## Distance Fields

| Field | Classification | Notes |
|-------|----------------|-------|
| `distance_km` | **A** | geocentric_bodies, lunar, orbital, heliocentric_human → developer sections → DataTree |
| `distance_million_km` | **A** | Same branches as `distance_km` |

---

## Cartesian Position Fields

| Field | Classification | Notes |
|-------|----------------|-------|
| `x_km` | **A** | Under `position_au` in geocentric_states + heliocentric_states |
| `y_km` | **A** | Same |
| `z_km` | **A** | Same |

**Scope gap (F for path, not producer):** No `position_au` / `x_km` on `derived.lunar` top-level or `derived.motion` — Cartesian km only on body snapshots.

---

## Velocity Fields

| Field | Classification | Notes |
|-------|----------------|-------|
| `velocity_km_per_day` | **A** | Body snapshots + lunar; Observatory developer sections |
| `velocity_km_per_s` | **A** | Same |
| `vx_km_per_day` | **A** | Nested under `velocity_au_per_day` |
| `vy_km_per_day` | **A** | Same |
| `vz_km_per_day` | **A** | Same |
| `vx_km_per_s` | **A** | Same |
| `vy_km_per_s` | **A** | Same |
| `vz_km_per_s` | **A** | Same |

**Cosmology tab:** **E** for all velocity km fields (displays `speed_au_per_day` only).

**Conditional F:** When `speed_au_per_day` / `velocity_au_per_day` absent on a body, velocity km fields are not generated (expected optional behavior).

---

## Rate Fields

| Field | Classification | Notes |
|-------|----------------|-------|
| `distance_rate_km_per_day` | **A** | geocentric.rates, lunar, motion, orbital |
| `distance_rate_km_per_s` | **A** | Same branches |
| `longitude_rate_arcsec_per_hour` | **A** / **F** | **A** in `geocentric_bodies.*.rates` and `motion.*`. **F** in `orbital.earth` (canonical `longitude_rate_deg_per_day` exists; enrich_orbital_body skips angular conversion). |

**Related (not in audit list):** `heliocentric_longitude_rate_arcsec_per_hour`, `geocentric_longitude_rate_arcsec_per_hour`, `latitude_rate_arcsec_per_hour` — all **A** where parent rates exist (motion + geocentric rates).

---

## Metadata Fields

| Field | Classification | Notes |
|-------|----------------|-------|
| `unit_family` | **A** | Rendered as DataTree scalar on enriched dicts |
| `canonical_unit` | **A** | Same |
| `derived_units` | **A** | Rendered as array group |

**Barycentric section:** metadata **A** on direct km fields via `propagate_barycentric_human`; does not add `distance_km` family.

---

## Cross-Layer Findings

### No D instances

`asdict` serialization in `derived_metrics_to_dict` and `view_model_to_dict` is lossless. No human field disappears between build and JSON.

### No C instances (View Model)

Developer observatory sections use direct reference assignment for enriched derived branches. No human field stripped at mapping.

### B instances

| Surface | Fields | Reason |
|---------|--------|--------|
| `include_derived=false` default | All derived-only paths | Derived branch not in JSON root — fields still reachable via `view_model` |
| Cosmology tab (`index.tsx`) | All human-scale fields | Curated AU display; enriched data in payload unused |

### E instances

| Surface | Fields |
|---------|--------|
| Cosmology tab | `distance_km`, `distance_million_km`, all `*_km*` velocity/rate fields |
| Observatory collapsed accordions | All fields in closed sections (present in state, not visible until expand) |

### F instances

| Field / context | Reason |
|-----------------|--------|
| `longitude_rate_arcsec_per_hour` @ `orbital.earth` | `enrich_orbital_body` omits `append_longitude_rate_fields` |
| All human fields @ `aspects`, `screening`, `live_time`, `diagnostics`, `earth_orientation` | Out of scope — no canonical AU sources for conversion |
| `distance_km` @ `heliocentric_human.moon` | Moon excluded from `_heliocentric_body_dicts` |
| Cartesian/velocity km @ `motion` top-level | Motion dict is rates-only by design |
| `distance_km` @ `direct_metrics` | Direct layer intentionally canonical-only |

---

## Section-Level Summary

| Developer section | Human-scale exposure |
|-------------------|---------------------|
| Live Time | None (by design) |
| Diagnostics | None (by design) |
| Heliocentric States | **Full A** (8 bodies) |
| Geocentric States | **Full A** (9 bodies) |
| Lunar Metrics | **Full A** |
| Planetary Motion | **Partial A** — rates only, no position/distance km |
| Aspects & Separations | None (by design) |
| Eclipse Screening | None (by design) |
| Orbital Metrics | **Partial A** — missing `longitude_rate_arcsec_per_hour` on earth |
| Earth Orientation | None (by design) |
| Barycentric Systems | Metadata **A**; uses direct km naming, not Phase 17E `distance_km` |

---

## Phase 17E.2 Recommendations (informational only — no changes made)

1. **Orbital earth angular rate:** Call `append_longitude_rate_fields` in `enrich_orbital_body` or post-process `orbital.earth`.
2. **Heliocentric moon:** Add moon to `heliocentric_human` if parity required.
3. **Cosmology tab:** Optionally surface `distance_km` / `velocity_km_per_s` from nested `geocentric` or observatory paths.
4. **Barycentric:** Clarify whether `distance_from_sun_km` should also receive `distance_million_km` alias for consistency.

---

## Audit Artifacts

| Document | Path |
|----------|------|
| Derived inventory | `docs/COSMOLOGY_PHASE17E1_DERIVED_INVENTORY.md` |
| Derived structure | `docs/COSMOLOGY_PHASE17E1_DERIVED_STRUCTURE.md` |
| View model mapping | `docs/COSMOLOGY_PHASE17E1_VIEWMODEL_MAPPING.md` |
| API surface | `docs/COSMOLOGY_PHASE17E1_API_SURFACE.md` |
| React consumption | `docs/COSMOLOGY_PHASE17E1_REACT_CONSUMPTION.md` |
| Field lineage | `docs/COSMOLOGY_PHASE17E1_FIELD_LINEAGE.md` |
| This summary | `docs/COSMOLOGY_PHASE17E1_PROPAGATION_SUMMARY.md` |

**Code modified:** None (audit only).
