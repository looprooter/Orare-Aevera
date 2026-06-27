# Phase 18D.4 — AST Calendar Boundary Isolation

**Date:** 2026-06-01  
**Phase tag:** 18D.4  
**Status:** Implemented

---

## Objective

Remove registry/indexer knowledge from COSMOLOGY while preserving identical AST calendar output in live mode and enabling artifact-safe resolution in artifact mode.

Per audit: [`CALENDAR_PHASE18D4A_AST_BOUNDARY_AUDIT.md`](CALENDAR_PHASE18D4A_AST_BOUNDARY_AUDIT.md)

---

## Old Architecture (Violation)

```
GET /cosmology/live
  → resolve_ast_oracle_calendar
  → CalendarQueryAPI()
  → api.cache
  → calendar_registry / dynamic_registry
  → CALENDAR/indexer/calendar/lookup.calendar_day_containing
  → CALENDAR/indexer/dynamic/lookup.calendar_solar_year_index_at
```

COSMOLOGY imported CALENDAR indexer modules and read implementation internals.

---

## New Architecture

```
GET /cosmology/live
  → resolve_ast_oracle_calendar
  → CalendarQueryAPI.ast_calendar_at(mayan_atomic_s)
  → PanelProvider.ast_calendar_at
       ├─ LivePanelProvider → resolve_ast_calendar_live (CALENDAR-internal)
       └─ ArtifactPanelProvider → resolve_ast_calendar_frozen (CALENDAR-internal)
```

COSMOLOGY only calls a public CalendarQueryAPI query. All registry/indexer/frozen logic stays inside CALENDAR.

---

## New Public API Surface

### `CalendarQueryAPI.ast_calendar_at(mayan_atomic_s: float) -> dict[str, int] | None`

Returns:

```json
{"day": <int>, "month": <int>, "year": <int>}
```

or `null` when resolution fails.

### `PanelProvider.ast_calendar_at(mayan_atomic_s) -> AstCalendarDate | None`

Provider-level delegation (live default in base; artifact override).

### `CALENDAR/api/ast_calendar.py`

Internal resolution module (not imported by COSMOLOGY):

| Function | Mode |
|----------|------|
| `resolve_ast_calendar_live(cache, t)` | Live — indexer lookups via `CalendarCache` |
| `resolve_ast_calendar_frozen(bundle, t)` | Artifact — `temporal_index.json` + month panel cell scan |

---

## Live Mode Path

```
CalendarQueryAPI(mode=live)
  → LivePanelProvider
  → PanelProvider.ast_calendar_at
  → resolve_ast_calendar_live(self.cache, t)
  → calendar_day_containing + calendar_solar_year_index_at + SIGN_NAMES
```

Behavior unchanged from pre-18D.4 (logic moved from COSMOLOGY into CALENDAR).

---

## Artifact Mode Path

```
CalendarQueryAPI(mode=artifact)
  → ArtifactPanelProvider.ast_calendar_at  [override]
  → resolve_ast_calendar_frozen(frozen_bundle, t)
  → frozen_graph_lookup (temporal_index.json)
  → month panel cell interval scan (pre-baked JSON)
  → SIGN_NAMES (CALENDAR-internal)
```

No `api.cache`, no `CalendarLiveEngine`, no `load_cache_from_graphs`, no indexers.

---

## COSMOLOGY Changes

`COSMOLOGY/output/view_model/ast_oracle_time.py`:

- **Removed:** `CALENDAR/indexer/*` imports, `SIGN_NAMES`, `api.cache`, registry access
- **Added:** `_calendar_api().ast_calendar_at(mayan_atomic_s)` only

`AstOracleCalendar` dataclass retained for Observatory presentation layer.

---

## Verification — COSMOLOGY Independence

| Criterion | Status |
|-----------|--------|
| No `CALENDAR/indexer/calendar/lookup` in COSMOLOGY | ✓ |
| No `CALENDAR/indexer/dynamic/lookup` in COSMOLOGY | ✓ |
| No `api.cache` in `ast_oracle_time.py` | ✓ |
| No `calendar_registry` / `dynamic_registry` in COSMOLOGY | ✓ |
| AST via public `CalendarQueryAPI` query | ✓ |
| Live output parity | ✓ (tests) |
| Artifact mode without `load_cache_from_graphs` | ✓ (tests) |
| Calendar API contracts unchanged | ✓ (no `/calendar/*` route changes) |

---

## Files Modified

| File | Change |
|------|--------|
| `CALENDAR/api/ast_calendar.py` | **Added** — live + frozen AST resolution |
| `CALENDAR/api/CalendarQueryAPI.py` | `ast_calendar_at()` public method |
| `CALENDAR/provider/panels/base.py` | `ast_calendar_at()` default (live) |
| `CALENDAR/provider/panels/artifact_provider.py` | `ast_calendar_at()` override (frozen) |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | Delegate to public API only |
| `tests/test_calendar_phase18d4_ast_boundary.py` | **Added** — boundary acceptance tests |

**Not modified:** Panel renderer, artifact format, React UI, `/calendar/*` routes, Observatory JSON shape.

---

## Test Results

| Suite | Result |
|-------|--------|
| `test_calendar_phase18d4_ast_boundary.py` | **5/5 passed** |
| `test_cosmology_phase17hd4_ast_date_restoration.py` | **3/3 passed** |
| `test_cosmology_phase17hd3_temporal_decoupling.py` | **passed** |
| `test_calendar_phase18d3_artifact_purity.py` | **passed** |
| Combined run | **21/21 passed** |

---

## Remaining Blockers for Phase 18D.5

1. **`api/server.py` module-level `_calendar_api`** — separate singleton from COSMOLOGY AST resolver; mode fixed at server import time for `/calendar/*` only.
2. **`ast_oracle_time._calendar_api()` `@lru_cache`** — AST and any other COSMOLOGY calendar use share one cached `CalendarQueryAPI` per process; mode fixed on first AST resolve.
3. **COSMOLOGY still depends on CALENDAR package** at import time (by design — boundary isolation, not removal).
4. **`PanelProvider.base` still uses cache/indexers** for `calendar_snapshot`, `registry_summary`, etc. — acceptable; only AST path was in scope.
5. **Packaged COSMOLOGY-only deployment** still requires CALENDAR artifact bundle on PYTHONPATH — AST resolution routes through `CalendarQueryAPI`.

---

*End of Phase 18D.4 AST calendar boundary isolation.*
