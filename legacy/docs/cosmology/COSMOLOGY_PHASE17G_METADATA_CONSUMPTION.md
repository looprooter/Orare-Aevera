# Phase 17G — Metadata Consumption & Interactive Field Intelligence

**Date:** 2026-06-01  
**Purpose:** Upgrade Phase 17F static registry into an interactive semantic consumption layer for Developer Observatory — without altering the data pipeline.

---

## Architecture (4 layers)

```
1. CosmicEngine          (math)
2. Derived Metrics       (physics + conversion)
3. Field Metadata Registry (meaning)
4. UI Consumption Layer  (tooltips + interpretation)
```

Pipeline values unchanged:

```
CosmicEngine → Direct Metrics → Derived Metrics → View Model → UI
```

Metadata sits beside the pipeline, not inside it.

---

## Schema Extensions (v2)

`FieldMetadata` adds optional presentation fields:

| Field | Type | Purpose |
|-------|------|---------|
| `short_description` | string | One-line summary for tooltips |
| `interpretation` | string | Semantic meaning in plain language |
| `examples` | string[] | Illustrative reference values |
| `related_fields` | string[] | Linked registry field IDs |
| `display_priority` | int | Future sort/group hint |

All entries receive `short_description`, `interpretation`, and `display_priority` via `_finalize_entry()`.

### Display priority bands

| Range | Family |
|-------|--------|
| 100–199 | Distance |
| 110–119 | Position |
| 200–299 | Velocity |
| 300–399 | Angular motion |
| 400–499 | Orbital rates |
| 500–599 | Lunar / illumination |
| 600–699 | Orientation |
| 750+ | Metadata / time / diagnostics |

---

## API

```
GET /cosmology/metadata/fields
```

```json
{
  "registry": "cosmology_field_metadata_v2",
  "count": 63,
  "fields": {
    "distance_km": {
      "id": "distance_km",
      "short_description": "Distance in kilometers from the reference center.",
      "interpretation": "Distance between two celestial reference frames.",
      "examples": ["Moon ≈ 384,400 km", "Mars: 55M–400M km"],
      "related_fields": ["distance_au", "distance_million_km", "distance_rate_km_per_day"],
      "display_priority": 101,
      ...
    }
  }
}
```

Static endpoint — fetched once on Observatory mount, not polled.

---

## Python consumption API

```python
from COSMOLOGY.metadata import build_field_tooltip

build_field_tooltip("distance_km")
# → { field_id, description, interpretation, related_fields, examples, ... }
```

`COSMOLOGY/metadata/consumption.py` — presentation-only tooltip builder.

---

## React consumption

| File | Role |
|------|------|
| `hooks/useFieldMetadata.ts` | Memoized `getFieldMetadata`, `getRelatedFields`, `getFieldTooltip` |
| `lib/fieldMetadata.ts` | `buildFieldTooltip`, `metadataForDisplay` |
| `components/metadata/FieldTooltip.tsx` | Hover (web) / tap (mobile) tooltip panel |
| `components/metadata/MetadataCollapsible.tsx` | `▸ metadata` collapsible node |
| `ObservatoryDataTree.tsx` | Attaches tooltip + collapsible metadata per scalar field |

### Developer Observatory behavior (unchanged core)

- Literal field IDs preserved
- Full recursive tree preserved
- No relabeling, filtering, or reordering
- **Added:** tooltip on scalar rows; collapsible `metadata` child nodes

Example:

```
distance_km                    384400.12
  ▸ metadata
```

Expand metadata or hover/tap row for tooltip content.

---

## Explicit invariants

| Constraint | Status |
|------------|--------|
| CosmicEngine unchanged | ✓ |
| Direct / Derived / View Model unchanged | ✓ |
| `/cosmology/live` payload unchanged | ✓ |
| CALENDAR unchanged | ✓ |
| Developer labels literal | ✓ |
| No Astronomy/Astrology curation yet | ✓ (`visible_in` ready) |

**Metadata registry remains descriptive only — never a calculation layer.**

---

## Tests

- `tests/test_cosmology_phase17g_metadata_consumption.py` — v2 extensions, tooltip builder, serialization, purity
- `tests/test_cosmology_phase17f_metadata_registry.py` — updated for v2 schema

---

## Phase 17H readiness

`visible_in`, `display_priority`, and `interpretation` prepare for:

- Astronomy platform labels
- Astrology symbolic mapping
- Per-platform field curation

Not implemented in 17G.

---

## Files added / modified

| Path | Change |
|------|--------|
| `COSMOLOGY/metadata/field_types.py` | v2 schema |
| `COSMOLOGY/metadata/field_registry.py` | Enrichment + overrides |
| `COSMOLOGY/metadata/consumption.py` | `build_field_tooltip` |
| `COSMOLOGY/metadata/__init__.py` | Export tooltip builder |
| `api/server.py` | Registry v2 |
| `AstroApp/src/hooks/useFieldMetadata.ts` | Hook |
| `AstroApp/src/lib/fieldMetadata.ts` | Client helpers |
| `AstroApp/src/components/metadata/FieldTooltip.tsx` | Tooltip UI |
| `AstroApp/src/components/metadata/MetadataCollapsible.tsx` | Collapsible metadata |
| `AstroApp/src/components/ObservatoryDataTree.tsx` | Consumption wiring |
| `AstroApp/src/app/observatory.tsx` | Hook integration |
