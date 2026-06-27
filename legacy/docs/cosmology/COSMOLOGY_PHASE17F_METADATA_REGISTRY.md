# Phase 17F — Canonical Field Metadata Registry

**Date:** 2026-06-01  
**Purpose:** Establish machine-readable semantic definitions for all exposed Observatory fields before any platform relabeling or tooltip UX (Phase 17G).

---

## Why Metadata Now

Developer Observatory fields like `velocity_km_per_s` and `longitude_rate_arcsec_per_hour` will eventually receive different presentation labels on Astronomy and Astrology platforms. The underlying field IDs never change — only presentation changes.

A canonical registry must exist **before** curation begins so that:

- Field identity remains stable across platforms
- Descriptions and units are defined once
- Future tooltips and filters can reference a single source of truth

---

## Architecture

```
CosmicEngine
      ↓
Direct Metrics
      ↓
Derived Metrics
      ↓
View Model
      ↓
Metadata Registry  ← static, descriptive only
      ↓
Developer Observatory
```

### Layer rules

| Layer | Role |
|-------|------|
| `COSMOLOGY/metadata/` | Static registry — no calculations |
| `GET /cosmology/metadata/fields` | Presentation API — returns full registry |
| `ObservatoryDataTree` | Attaches metadata beneath scalar field rows |

The metadata registry is **outside** Direct, Derived, and View Model generation. It does not modify pipeline output.

### Constraints

- No engine imports
- No derived imports
- No React logic in Python registry
- No calculations in metadata
- Developer labels remain **literal** (`label = id`)
- No filtering, hiding, or relabeling in Phase 17F

---

## Schema

Each `FieldMetadata` entry supports:

| Field | Type | Description |
|-------|------|-------------|
| `id` | string | Canonical field identifier |
| `label` | string | Developer display label (literal id) |
| `description` | string | Concise technical description |
| `unit` | string \| null | Human unit string when applicable |
| `canonical_source` | string \| null | Source canonical field for conversions |
| `family` | string | Semantic family (distance, velocity, angular_rate, …) |
| `category` | string | Observatory section category |
| `layer` | `direct` \| `derived` \| `view_model` | Origin layer of the value |
| `is_human_scale` | bool | True for Phase 17E human conversions |
| `is_canonical` | bool | True for canonical AU/deg/fraction sources |
| `visible_in` | string[] | Future platform visibility (`developer`, `astronomy`, `astrology`) |

---

## Examples

### Human-scale distance

```json
{
  "id": "distance_km",
  "label": "distance_km",
  "description": "Distance between the reference center and the body in kilometers.",
  "unit": "km",
  "canonical_source": "distance_au",
  "family": "distance",
  "category": "geocentric",
  "layer": "derived",
  "is_human_scale": true,
  "is_canonical": false,
  "visible_in": ["developer", "astronomy"]
}
```

### Angular rate

```json
{
  "id": "longitude_rate_arcsec_per_hour",
  "label": "longitude_rate_arcsec_per_hour",
  "description": "Angular motion in ecliptic longitude expressed in arcseconds per hour.",
  "unit": "arcsec/hour",
  "canonical_source": "longitude_rate_deg_per_day",
  "family": "angular_rate",
  "category": "motion",
  "layer": "derived",
  "is_human_scale": true,
  "is_canonical": false,
  "visible_in": ["developer", "astronomy", "astrology"]
}
```

### Canonical source

```json
{
  "id": "distance_au",
  "label": "distance_au",
  "description": "Distance between the reference center and the body in astronomical units.",
  "unit": "AU",
  "canonical_source": null,
  "family": "distance",
  "category": "geocentric",
  "layer": "direct",
  "is_human_scale": false,
  "is_canonical": true,
  "visible_in": ["developer", "astronomy", "astrology"]
}
```

---

## Registry Location

```
COSMOLOGY/metadata/
├── __init__.py
├── field_types.py      # FieldMetadata dataclass
└── field_registry.py   # Static entries + lookup API
```

---

## API

### Python

```python
from COSMOLOGY.metadata import (
    get_field_metadata,
    has_metadata,
    get_all_field_metadata,
    get_fields_by_family,
    get_fields_by_category,
    get_fields_by_platform,
)

get_field_metadata("distance_km")   # dict | None
has_metadata("distance_km")         # True
get_all_field_metadata()            # dict[str, dict]
get_fields_by_family("distance")
get_fields_by_category("lunar")
get_fields_by_platform("astrology")
```

### HTTP

```
GET /cosmology/metadata/fields
```

Response:

```json
{
  "registry": "cosmology_field_metadata_v1",
  "count": 62,
  "fields": { ... }
}
```

Static — safe to fetch once and cache in the UI (not polled every 5s).

---

## UI Integration (Phase 17F)

`ObservatoryDataTree` accepts optional `fieldMetadata` map. For each scalar field row:

```
distance_km          384400.12
  metadata
    description      Distance between the reference center...
    unit             km
    canonical_source distance_au
    family           distance
    ...
```

- No tooltips
- No icons
- No hover behavior
- No visual redesign
- Unknown fields: metadata lookup returns null — row renders value only

`observatory.tsx` fetches registry once on mount via `fetchFieldMetadataRegistry()`.

---

## Human-Scale Visibility Verification

Phase 17F confirmed Developer Observatory continues to render all Phase 17E/E.2 fields without filtering:

- `distance_km`, `distance_million_km`
- `velocity_km_per_day`, `velocity_km_per_s`
- `vx_km_per_s`, `vy_km_per_s`, `vz_km_per_s` (and `_km_per_day` variants)
- `distance_rate_km_per_day`, `distance_rate_km_per_s`
- `longitude_rate_arcsec_per_hour` (+ heliocentric/geocentric named variants)
- `latitude_rate_arcsec_per_hour`
- `unit_family`, `canonical_unit`, `derived_units`

`ObservatoryDataTree` remains exhaustive — metadata is additive only.

---

## Future: Phase 17G Tooltips

Registry provides `description`, `unit`, and `canonical_source` for tooltip content. Phase 17G can add hover UX without changing field IDs or pipeline math.

---

## Future: Astronomy / Astrology Platforms

`visible_in` pre-declares platform visibility. Future curation maps registry entries to platform-specific labels without renaming underlying JSON keys.

---

## Explicit Statement

**The metadata registry is descriptive only.**

It must never become a calculation layer. It exists solely to give semantic meaning to already-generated values and to support future UI platforms and tooltips.

**CosmicEngine mathematics unchanged.**  
**CALENDAR unchanged.**  
**Direct / Derived / View Model generation unchanged.**

---

## Tests

`tests/test_cosmology_phase17f_metadata_registry.py` — registry load, lookup, schema, human-scale coverage, import purity, Developer Observatory path integration.

---

## Files Added / Modified

| File | Change |
|------|--------|
| `COSMOLOGY/metadata/field_types.py` | Schema |
| `COSMOLOGY/metadata/field_registry.py` | Registry + API |
| `COSMOLOGY/metadata/__init__.py` | Exports |
| `api/server.py` | `GET /cosmology/metadata/fields` |
| `AstroApp/src/types/fieldMetadata.ts` | TS types |
| `AstroApp/src/lib/cosmicApi.ts` | `fetchFieldMetadataRegistry` |
| `AstroApp/src/components/ObservatoryDataTree.tsx` | Metadata attachment |
| `AstroApp/src/components/observatory/DeveloperPlatform.tsx` | Pass metadata |
| `AstroApp/src/app/observatory.tsx` | Fetch registry once |
