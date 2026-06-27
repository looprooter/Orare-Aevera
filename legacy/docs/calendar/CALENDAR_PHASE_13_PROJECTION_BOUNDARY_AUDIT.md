# CALENDAR Phase 13 — Projection Boundary Audit

**Audit date:** Phase 13 (read-only)  
**Question:** Does projection remain a pure transform layer?

---

## Expected boundary

Projection **may consume:**
- `CalendarRegistry` (Layer 1)
- `SwasWeekModel` (Layer 2)
- `EclProjectionModel` (Layer 2 display overlay)

Projection **must not:**
- Mutate indexer or SWAS state
- Contain anchor assignment or week segmentation logic
- Run SWAS Rules B/C/D

---

## Module audit

### `projection/panel_projection.py`

| Check | Result |
|-------|--------|
| Consumes `CalendarRegistry` | ✔ read-only iteration |
| Consumes `SwasWeekModel` | ✔ via `day_to_week_id` |
| Mutates registry | ✔ none |
| Indexing logic | ✔ none — derives panel roles from SWAS cohabitation |
| SWAS reconciliation | ✔ none |

**Verdict:** CLEAN projection

---

### `projection/month_projection.py`

| Check | Result |
|-------|--------|
| Consumes `CalendarRegistry` | ✔ |
| Consumes `SwasWeekModel` | ✔ optional inject via `swas_model` |
| Consumes `PanelProjectionMap` | ✔ optional inject |
| Calls `build_swas_week_model` | ⚠ fallback when `swas_model=None` |
| Mutates registry | ✔ none |
| Indexing logic | ✔ none |

**Note:** Fallback SWAS build is a **compile trigger**, not indexing. Phase 12 `compiled_cache` + Phase 13 provider avoid repeated fallback in production paths.

**Verdict:** CLEAN (with compile fallback for direct callers)

---

### `projection/dynamic_projector.py`

| Check | Result |
|-------|--------|
| Scope | DynamicCycleRegistry → CalendarStructure |
| SWAS | ✔ not involved |
| Layer 1 only | ✔ astronomical structure presentation |

**Verdict:** CLEAN — parallel to SWAS, not part of zodiac week path

---

### `projection/panel_lookup.py`

| Check | Result |
|-------|--------|
| Delegates to `panel_projection` | ✔ |
| Indexer lookup for window days | ✔ uses `indexer/calendar/lookup` only |

**Verdict:** CLEAN

---

### `CALENDAR_UI_GRID_ADAPTER/`

| Check | Result |
|-------|--------|
| Consumes `MonthProjection` | ✔ |
| Mutates truth | ✔ none — slot placement only |

**Verdict:** CLEAN

---

### `AstroApp/calendar_ui_v1/`

| Check | Result |
|-------|--------|
| `month_view.py` | Consumes `build_month_projection` ✔ |
| `renderer.py` | Passes through to month_view ✔ |
| `cell_view.py` | Reads day + panel projection roles ✔ |
| Indexing / SWAS | ✔ none |

**Verdict:** CLEAN

---

## SWAS as sole secondary index

| Layer | Can reinterpret week structure? |
|-------|------------------------------|
| `indexer/calendar/` | ✔ (canonical phase-interval weeks) |
| `swas_reconciler/` | ✔ (zodiac-calendar weeks) |
| `projection/` | ✘ |
| `provider/` | ✘ (serves precompiled data only) |

**Verdict:** SWAS remains the **only** secondary index layer for zodiac week grouping.

---

## Leak check — projection → indexer write

| Pattern searched | Found |
|------------------|-------|
| Assignment to `calendar_registry.calendar_days` | ✘ |
| Mutation of `lunar_week_index` in projection | ✘ |
| `CalendarIndexer.index()` in projection | ✘ |

**Verdict:** No projection → indexer write path.

---

## Leak check — projection → SWAS influence

| Pattern | Found |
|---------|-------|
| Projection calls `apply_swas_v2_reconciliation` | ✘ |
| Projection modifies `SwasWeekModel` in place | ✘ |

**Verdict:** No projection → SWAS mutation.

---

## Provider boundary (Phase 13)

| Component | Indexing | SWAS recompute | Projection |
|-----------|----------|----------------|------------|
| `MemoryCacheBackend` | At cache build | Once (compiled_cache) | Per panel via provider |
| `ArtifactDiskBackend` | At cache load | Never | Precomputed JSON |

Providers do not add a fourth truth layer.

---

## Conclusion

**Projection boundary: INTACT**

- Projection consumes Layer 1 + Layer 2 outputs only.
- No indexing or SWAS logic in projection modules.
- SWAS is the sole secondary index for zodiac week reinterpretation.
- Phase 12 compiled cache and Phase 13 provider reduce repeated SWAS compile without changing boundaries.
