# Phase 17E.1 — API Surface Audit

**Audit type:** Read-only  
**Files:** `COSMOLOGY/output/pipeline.py`, `api/server.py`

---

## Endpoint

```
GET /cosmology/live
GET /cosmology/live?t={mayan_atomic_s}
GET /cosmology/live?include_direct=true
GET /cosmology/live?include_derived=true
GET /cosmology/live?include_direct=true&include_derived=true
```

Handler: `get_cosmology_live()` → `build_live_output(_engine, t)` → `live_output_to_dict(...)`

---

## Default: `GET /cosmology/live` (no query flags)

### Root keys

```json
{
  "pipeline": "cosmology_live_v1",
  "architecture": { ... },
  "view_model": { "layer": "view_model", ... }
}
```

**Not returned:** `direct_metrics`, `derived_metrics`

### Human-scale field presence

Human-scale fields are present **inside** `view_model` at:

| Path prefix | Human fields |
|-------------|--------------|
| `view_model.observatory.developer.heliocentric_states.*` | Full enrichment (9 bodies minus moon) |
| `view_model.observatory.developer.geocentric_states.*` | Full enrichment (9 bodies) |
| `view_model.observatory.developer.lunar_metrics` | Distance, rate, velocity km + illumination |
| `view_model.observatory.developer.planetary_motion.*` | Rate km + arcsec/hour |
| `view_model.observatory.developer.orbital_metrics.*` | Distance + distance-rate km |
| `view_model.lunar` | Same as derived lunar |
| `view_model.motion.planets.*` | Same as derived motion |
| `view_model.orbital.*` | Same as derived orbital |
| `view_model.planets.*.geocentric` | Full geocentric enrichment |
| `view_model.planets.*.motion` | Motion enrichment when present |

**Absent from default payload root:** standalone `derived_metrics` branch (must use `include_derived=true`).

**Absent at `view_model.sun|earth|moon` top level:** `distance_km`, `velocity_km_per_s` (direct `_body_summary` only).

### Serialization

`live_output_to_dict` → `view_model_to_dict` → `asdict(ViewModel)`. **No field filtering.** Runtime check: `distance_km` appears in JSON at `view_model.observatory.developer.geocentric_states.moon.distance_km` ✓

---

## `include_direct=true`

### Additional root key

`direct_metrics`

### Human-scale fields

**None.** `direct_metrics_to_dict()` serializes `BodyDirectMetrics` via `asdict` — canonical AU/day fields only. Runtime: `'distance_km' in json.dumps(direct_metrics)` → **False**.

Direct additive may contain engine-native km fields (`distance_from_sun_km`, `emb_offset_km`) — these predate Phase 17E naming and are not the `distance_km` family.

---

## `include_derived=true`

### Additional root key

`derived_metrics`

### Human-scale fields

**Full derived tree** including all enrichment. Runtime: `'distance_km' in json.dumps(derived_metrics)` → **True**.

Structure matches `COSMOLOGY_PHASE17E1_DERIVED_STRUCTURE.md`.

---

## `include_direct=true&include_derived=true`

Root keys:

```
pipeline, architecture, view_model, direct_metrics, derived_metrics
```

Human fields in `view_model` and `derived_metrics`; not in `direct_metrics`.

---

## Comparison Matrix

| Query | `view_model` | `direct_metrics` | `derived_metrics` | Human fields in response |
|-------|-------------|------------------|-------------------|--------------------------|
| (default) | ✓ | ✗ | ✗ | Yes — nested in view_model only |
| `include_direct=true` | ✓ | ✓ | ✗ | Yes — view_model only |
| `include_derived=true` | ✓ | ✗ | ✓ | Yes — view_model + derived_metrics |
| both flags | ✓ | ✓ | ✓ | Yes — view_model + derived_metrics |

---

## Serialization Omission Verdict

**No serialization layer strips human-scale fields** after `build_derived_metrics()` / `build_view_model()`. `asdict` is lossless for dict-valued fields.

Classification **D (serialization omission)** does not apply to any audited Phase 17E field that exists in the in-memory derived/view-model objects.

---

## Legacy Endpoint Note

`GET /state` returns raw `cosmic_state_to_dict` — outside the Phase 17B+ pipeline. Not audited here; Observatory does not use it.
