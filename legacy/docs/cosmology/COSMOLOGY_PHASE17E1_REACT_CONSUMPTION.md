# Phase 17E.1 — React Consumption Audit

**Audit type:** Read-only  
**Files:** `AstroApp/src/app/observatory.tsx`, `DeveloperPlatform.tsx`, `ObservatoryDataTree.tsx`, `ObservatoryAccordion.tsx`, `PlatformSelector.tsx`, `cosmicApi.ts`

---

## Endpoint Called

| Screen | Function | URL |
|--------|----------|-----|
| **Observatory** (`observatory.tsx`) | `fetchCosmologyLive()` | `GET {API}/cosmology/live` (no flags) |
| Cosmology tab (`index.tsx`) | `fetchCosmologyLive()` | Same — **separate audit surface** |

`fetchCosmologyLive()` (`cosmicApi.ts:69–79`) does not pass `include_direct` or `include_derived`.

---

## Observatory State Flow

```
fetchCosmologyLive()
  → res.json() as CosmologyLiveResponse
  → setPlatforms(data.view_model.observatory)
  → DeveloperPlatform(sections={platforms.developer})
  → ObservatoryAccordion per section
  → ObservatoryDataTree(data={sections[key]})
```

### JSON paths read

| State variable | Source path | Cached? |
|----------------|-------------|---------|
| `platforms` | `response.view_model.observatory` | Yes — React `useState` |
| Developer sections | `platforms.developer.{section_key}` | Same object reference |

**Discarded at fetch:** `view_model` siblings outside `observatory` (meta, planets, lunar, etc.) are fetched over the wire but **not stored** in Observatory state.

Refresh: `setInterval(..., 5000)` in `observatory.tsx` — UI-only polling.

---

## DeveloperPlatform Section Keys

Maps 11 accordion sections to `sections[key]` (`DeveloperPlatform.tsx:6–22`):

| Accordion title | Key | Data source (from VM) |
|-----------------|-----|----------------------|
| Live Time | `live_time` | Direct time |
| Diagnostics & Validation | `diagnostics` | Direct audit |
| Heliocentric States | `heliocentric_states` | `derived.heliocentric_human` |
| Geocentric States | `geocentric_states` | `derived.geocentric_bodies` |
| Lunar Metrics | `lunar_metrics` | `derived.lunar` |
| Planetary Motion | `planetary_motion` | `derived.motion` |
| Planetary Aspects & Separations | `aspects_and_separations` | derived aspects |
| Eclipse Screening | `eclipse_screening` | `derived.screening` |
| Orbital Metrics | `orbital_metrics` | `derived.orbital` |
| Earth Orientation | `earth_orientation` | `direct.orientation` |
| Barycentric Systems | `barycentric_systems` | direct additive + metadata |

Skipped when `sections[key] === undefined` (none missing at runtime).

---

## ObservatoryDataTree Rendering Behavior

`ObservatoryDataTree.tsx` — recursive generic tree:

| Behavior | Human-field impact |
|----------|-------------------|
| **No key whitelist/blacklist** | All keys rendered including `distance_km`, `unit_family`, etc. |
| **Objects** | Expanded recursively with group labels |
| **Arrays** | All elements rendered |
| **Scalars** | `fmtValue()` — numbers ≥1e6 or <1e-4 use exponential notation |
| **Nested object preview** | N/A at leaf — objects always expanded, not summarized as `{…}` except when referenced as scalar parent incorrectly |
| **Metadata** | `unit_family`, `canonical_unit`, `derived_units` render as normal scalar/array rows |
| **Truncation** | None |

### Visibility caveat

`ObservatoryAccordion` collapses closed sections — data is in React state but **not mounted in DOM** when collapsed. This is UI fold behavior, not data filtering.

Default open: `live_time`, `lunar_metrics`, `planetary_motion` (`section_defaults` + component defaults).

---

## PlatformSelector

Switches between `developer`, `astronomy`, `astrology`. Only **developer** uses `ObservatoryDataTree` with human-enriched sections. Astronomy/Astrology are placeholder components with no live metrics.

---

## Cosmology Tab (`index.tsx`) — Secondary Surface

Uses full `CosmologyLiveResponse.view_model` but **curated rows only**:

- `BodyBlock` displays `distance_au`, `speed_au_per_day` — **not** `distance_km` or `velocity_km_per_s`
- Does not read `view_model.observatory`
- Human fields exist in payload at `view_model.planets.*.geocentric` but are **not displayed**

Classification for Cosmology tab: **E (React omission)** for human-scale distance/velocity fields.

---

## Filtering / Hiding Summary

| Mechanism | Present? |
|-----------|----------|
| Key filtering in fetch | No |
| Key filtering in state | No (observatory subtree only — scope reduction, not field stripping) |
| Key filtering in DataTree | No |
| Metadata suppression | No |
| Nested truncation | No |
| TypeScript types omit fields | Types are structural hints only; runtime JSON is not stripped |

---

## Observatory Verdict

For **Developer Observatory** + **ObservatoryDataTree**: human-scale fields present in `view_model.observatory.developer` are **rendered when their accordion section is expanded**. No React-layer omission of Phase 17E fields.
