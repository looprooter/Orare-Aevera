# Phase 18D.5.A — Artifact Completeness & Packaging Readiness Audit

**Date:** 2026-06-01  
**Phase tag:** 18D.5.A  
**Status:** Read-only forensic audit — no code changes

**Assumption:** `ORACLE_CALENDAR_MODE=artifact` unless noted otherwise.

**Prior phases audited:** 18D.1 PanelProvider · 18D.2 Renderer relocation · 18D.3 Artifact purity · 18D.4 AST boundary isolation

---

## Executive Summary

After Phase 18D.4, **all audited user-facing calendar and Observatory AST date paths can execute without running indexers, SWAS, projection builders, or `CalendarLiveEngine.load_cache_from_graphs()`** — provided artifact mode is active and a Phase 18D.3 purity bundle (`registry.json`, `temporal_index.json`, `month_panels/*.json`) is present.

However, a **packaged application cannot yet physically exclude live calendar compute modules from its distribution** without breaking Python import graphs, and **runtime mode is not guaranteed** without explicit environment configuration.

### Final Executive Answer

**YES WITH KNOWN GAPS**

The packaged calendar **can operate from frozen artifact data at runtime** for all audited user features, but packaging readiness is not complete for physical removal of live pipeline modules, default-mode configuration, singleton duplication, and boundary certification depth.

---

## Runtime Dependency Map (Artifact Mode)

```
HTTP Layer
  ├─ GET /calendar/*          → api/server.py:_calendar_api → CalendarQueryAPI
  └─ GET /cosmology/live      → build_live_output → resolve_ast_oracle_calendar
                                    → ast_oracle_time._calendar_api() → CalendarQueryAPI

CalendarQueryAPI (mode=artifact)
  → create_panel_provider → ArtifactPanelProvider
  → ArtifactDiskBackend
  → load_frozen_artifact()          [JSON IO only]
  → FrozenArtifactBundle
       ├─ manifest.json
       ├─ index.json
       ├─ registry.json
       ├─ temporal_index.json      [includes embedded event_graphs slice]
       ├─ swas_snapshot.json       [certification metadata; not user-runtime]
       └─ month_panels/*.json

COSMOLOGY (non-AST)
  → CosmicEngine / VSOP87           [independent of CALENDAR artifact path]
```

---

## Question 1 — User-Facing Feature Trace

| Feature | Entry Point | Full Call Chain (artifact mode) | Artifact Files Consumed | Runtime Compute | Live Structures Required | Packaging Ready? |
|---------|-------------|-------------------------------|-------------------------|-----------------|--------------------------|------------------|
| **Calendar Tab — month panel** | `GET /calendar/month` → `calendar_month()` | `server._calendar_api.month_panel` → `ArtifactPanelProvider.get_month_panel` → `FrozenArtifactBundle.month_panel` | `index.json`, `month_panels/{NNNN}.json` | O(1) dict lookup | None | **YES** |
| **Calendar Tab — month at time** | `GET /calendar/month?t=` | `month_panel_at` → `frozen_zodiac_window_index_at` → `get_month_panel` | `temporal_index.json`, `month_panels/*.json` | Range scan on frozen maps + panel read | None | **YES** |
| **Calendar Tab — now** | `GET /calendar/now` | `resolve_now` → `frozen_calendar_snapshot` + `get_month_panel` | `temporal_index.json`, `month_panels/*.json` | `now_mayan_atomic_s()` (COSMOLOGY time util) + frozen lookups | None | **YES** |
| **Calendar Tab — registry** | `GET /calendar/registry` | `registry_summary` → `registry.json` + `manifest.json` metadata | `registry.json`, `manifest.json` | Dict merge only | None | **YES** |
| **Calendar Tab — navigate month** | `GET /calendar/navigate/month` | `navigate_month` → panel read + window midpoint from panel JSON | `month_panels/*.json`, `temporal_index.json` (count) | Clamp index + JSON read | None | **YES** |
| **Calendar Tab — navigate year** | `GET /calendar/navigate/year` | `navigate_year` → `frozen_calendar_snapshot` + `frozen_first_zodiac_window_in_year` + panel read | `temporal_index.json`, `month_panels/*.json` | Frozen range/map scans | None | **YES** |
| **Calendar Tab — snapshot** | `GET /calendar/snapshot` | `calendar_snapshot` → `frozen_calendar_snapshot` → `frozen_graph_lookup` | `temporal_index.json` (incl. embedded `event_graphs`, `structure`) | Event interval scan via `phase_label_at` / `season_label_at` on **frozen** events | None | **YES** |
| **Calendar Tab — range** | `GET /calendar/range` | `range_query` → repeated `calendar_snapshot` | `temporal_index.json` | Stepped frozen snapshot assembly | None | **YES** |
| **Observatory — AST date** | `GET /cosmology/live` → `build_astronomy_platform` → `resolve_ast_oracle_calendar` | `ast_oracle_time._calendar_api().ast_calendar_at` → `ArtifactPanelProvider.ast_calendar_at` → `resolve_ast_calendar_frozen` | `temporal_index.json`, `month_panels/*.json` | `frozen_graph_lookup` + panel cell interval scan + `SIGN_NAMES` map | None | **YES** |
| **Observatory — ephemeris / bodies** | `GET /cosmology/live` (non-AST) | `CosmicEngine.compute_state` → Direct → Derived → ViewModel | None (COSMOLOGY) | Ephemeris compute | **CosmicEngine** (not CALENDAR live pipeline) | **N/A** (out of calendar artifact scope) |
| **Observatory — metadata** | `GET /cosmology/metadata/fields` | `get_all_field_metadata()` | None | Static registry | None | **YES** |

### React consumption (no direct CALENDAR imports)

| UI surface | HTTP endpoints used |
|------------|---------------------|
| Calendar tab (`calendar.tsx`) | `/calendar/now`, `/calendar/month`, `/calendar/navigate/month`, `/calendar/navigate/year`, `/calendar/registry` |
| Observatory AST (`observatoryAstTime.ts`) | `/cosmology/live` → `view_model.observatory.astronomy.mayan_atomic.ast_oracle_calendar` |

---

## Question 2 — Forbidden Symbol Reachability (Artifact Mode Runtime)

Audit of symbols requested, limited to **artifact-mode user/runtime paths** (not tests, scripts, compile-time, or live-mode-only code).

| Symbol | Example location | Reachable in artifact mode? | Packaging blocker? |
|--------|------------------|----------------------------|--------------------|
| `CalendarLiveEngine` | `provider/memory_cache.py`, `provider/panels/factory.py` | **Import:** YES (module load). **Execution:** NO (guarded / not called) | **YES** — import graph still loads live modules |
| `load_cache_from_graphs` | `models/calendar_live/builder.py` | **NO** (verified by tests patching it) | **NO** at runtime; **YES** at import if live modules required |
| `DynamicCycleIndexer` | `indexer/dynamic/indexer.py` | **NO** execution | **YES** if package physically removed |
| `CalendarIndexer` | `indexer/calendar/indexer.py` | **NO** execution | **YES** if package physically removed |
| `build_compiled_cache` | `state/compiled_cache.py` | **NO** | **YES** if package physically removed |
| `build_panel_projection` | `projection/panel_projection.py` | **NO** | **YES** if package physically removed |
| `render_month_panel` | `panel_renderer/renderer.py` | **NO** | **YES** if package physically removed |
| SWAS builders (`build_swas_week_model`, etc.) | `swas_reconciler/` | **NO** | **YES** if package physically removed |
| `EVENT_GRAPHS` (filesystem load) | `events/graphs/storage.py` | **NO** — artifact uses embedded `temporal_index.event_graphs` | **NO** at runtime for artifact paths |
| `phase_label_at` / `season_label_at` | `indexer/dynamic/indexer.py` | **YES** — called by `frozen_graph_lookup` on **deserialized frozen events** | **Partial** — code dependency, not indexer execution |
| `calendar_day_containing` | `indexer/calendar/lookup.py` | **NO** in artifact AST path (`resolve_ast_calendar_frozen` uses panel scan) | **NO** for artifact AST; **YES** if live-only code removed breaks `ast_calendar.py` import |
| `CalendarQueryAPI.cache` | `CalendarQueryAPI.py:67` | **Accessible but raises** in artifact mode | **Footgun** — not used by audited HTTP paths |

### Non-user artifact paths still referencing live symbols

| Path | Notes |
|------|-------|
| `compile_calendar_artifact()` | Build-time only — excluded from packaged runtime assumption |
| `phase14_artifact_certification` | Certification uses live provider for SWAS key match |
| Dev diagnostics (`calendar_ui_v1_diagnostics`) | Not user-facing |

---

## Question 3 — `resolve_ast_calendar_frozen()` Audit

**Location:** `CALENDAR/api/ast_calendar.py:98–127`  
**Invoked by:** `ArtifactPanelProvider.ast_calendar_at` (Phase 18D.4)

| Criterion | Finding |
|-----------|---------|
| **A. Uses only frozen artifact data** | **YES** — `FrozenArtifactBundle.temporal_index`, `bundle.event_graphs()` (from embedded JSON), `bundle.month_panels` |
| **B. Cannot fall back to live structures** | **YES** — no `cache`, no `resolve_ast_calendar_live` call; `ArtifactPanelProvider` overrides `ast_calendar_at` |
| **C. Cannot invoke CalendarLiveEngine** | **YES** |
| **D. Cannot invoke indexers** | **YES** — `DynamicCycleIndexer` / `CalendarIndexer` classes never instantiated |
| **E. Cannot invoke graph generation** | **YES** — reads pre-serialized `event_graphs` from `temporal_index.json`; does not call `read_event_graph` or EVENT_GRAPHS pipeline |
| **F. Deterministic from artifact inputs** | **YES** — pure scans over frozen tables and panel JSON; uses static `SIGN_NAMES` |

### Internal dependencies (not live compute)

- `frozen_graph_lookup` → range scans on `zodiac_window_map`, `solar_year_ranges`, `lunar_month_ranges`, `epoch_segment`
- `phase_label_at` / `season_label_at` → scan frozen `BoundaryEvent` tuples (module lives under `indexer.dynamic.indexer` but performs no indexing)
- `_cell_containing_in_panels` → linear scan of pre-baked month panel cells

---

## Question 4 — Boundary Testing Audit

| Boundary | Covered by artifact-mode tests? | Test file(s) | Confidence |
|----------|------------------------------|--------------|------------|
| Zodiac window transitions | **Partial** — full panel hash parity live vs artifact all 444 windows | `test_calendar_phase14_artifact_certification.py` | **Medium** — panel equality, not explicit boundary timestamps |
| Lunar month transitions | **NO** (artifact-specific) | — | **Low** |
| Solar year transitions | **NO** (artifact-specific) | — | **Low** |
| Solar day insertion boundaries | **NO** | — | **Low** |
| Epoch segment boundaries | **NO** (artifact-specific) | — | **Low** |
| Zodiac window boundaries (temporal lookup) | **Partial** — `calendar_snapshot` / `resolve_now` structure tests | `test_calendar_phase18d3_artifact_purity.py` | **Low–Medium** |
| AST date at sample instants | **YES** — live vs artifact parity sample | `test_calendar_phase18d4_ast_boundary.py` | **Medium** |
| AST date without live engine | **YES** — patched `load_cache_from_graphs` | `test_calendar_phase18d4_ast_boundary.py` | **High** |
| Navigate month | **YES** | `test_calendar_phase18d3_artifact_purity.py` | **Medium** |
| Navigate year | **NO** (artifact-specific) | — | **Low** |
| Registry summary shape | **YES** | `test_calendar_phase18d3_artifact_purity.py` | **Medium** |

**Note:** Phase 6 navigation/snapshot tests (`test_calendar_phase6.py`) use default **live** `CalendarQueryAPI()` fixture — not artifact-mode boundary certification.

---

## Question 5 — Artifact Completeness Matrix

### Bundle file roles

| File | Role at runtime |
|------|-----------------|
| `manifest.json` | Identity, version axes, `compiled_cache_key`, counts, `purity_bundle` flag |
| `registry.json` | Precomputed `registry_summary` body |
| `temporal_index.json` | Zodiac/solar/lunar ranges, epoch, embedded `event_graphs`, frozen `structure` |
| `swas_snapshot.json` | Certification reference (`compiled_cache_key`) — **not required for user runtime** |
| `index.json` | Panel path map |
| `month_panels/*.json` | Pre-baked panel JSON |

### API capability backing

| API capability | Classification | Primary artifact source |
|----------------|----------------|-------------------------|
| `month_panel` | **FULLY ARTIFACT BACKED** | `month_panels/*.json` |
| `navigate_month` | **FULLY ARTIFACT BACKED** | `month_panels/*.json`, window count from `temporal_index` |
| `navigate_year` | **FULLY ARTIFACT BACKED** | `temporal_index.json`, `month_panels/*.json` |
| `registry_summary` | **FULLY ARTIFACT BACKED** | `registry.json` + `manifest.json` |
| `resolve_now` | **FULLY ARTIFACT BACKED** | `temporal_index.json`, `month_panels/*.json` |
| `calendar_snapshot` | **FULLY ARTIFACT BACKED** | `temporal_index.json` (incl. embedded events + structure) |
| `ast_calendar_at` | **FULLY ARTIFACT BACKED** | `temporal_index.json`, `month_panels/*.json` |
| `month_panel_at` | **FULLY ARTIFACT BACKED** | `temporal_index.json`, `month_panels/*.json` |
| `range_query` | **FULLY ARTIFACT BACKED** | `temporal_index.json` (via repeated snapshot) |

### Partial / non-backed surfaces (not primary user HTTP paths)

| Surface | Classification | Reason |
|---------|----------------|--------|
| `CalendarQueryAPI.cache` | **NOT ARTIFACT BACKED** | Raises in artifact mode |
| `CalendarQueryAPI.registry` / `.calendar_registry` | **NOT ARTIFACT BACKED** | Raises in artifact mode |
| `CalendarQueryAPI._builder` / `live_engine()` | **NOT ARTIFACT BACKED** | Raises in artifact mode |
| SWAS row comparison (certification) | **NOT ARTIFACT BACKED** | Uses live compile reference |

---

## Question 6 — Packaging Simulation

**Scenario:** Physically remove from runtime availability:

- `CalendarLiveEngine`
- `DynamicCycleIndexer` / `CalendarIndexer`
- SWAS generation
- Projection builders
- Renderer
- Event graph generation
- Artifact compilation

**With `ORACLE_CALENDAR_MODE=artifact` and purity bundle present:**

### Would continue to work

| Functionality | Why |
|---------------|-----|
| Calendar month panel display | Pre-baked JSON |
| Calendar navigation (month/year) | Frozen maps + panels |
| Calendar registry summary | `registry.json` |
| Calendar now / snapshot / range | `temporal_index.json` |
| Observatory AST date (`ast_oracle_calendar`) | `resolve_ast_calendar_frozen` |
| Observatory ephemeris (positions, aspects, etc.) | COSMOLOGY `CosmicEngine` — separate from CALENDAR live pipeline |

### Would fail

| Failure | Cause |
|---------|-------|
| **Python import / package load** | `create_panel_provider` import chain pulls `CalendarLiveEngine` from `provider/factory.py` and `provider/panels/factory.py` even when artifact mode selected |
| **Python import / package load** | `CALENDAR/api/ast_calendar.py` imports `indexer.calendar.lookup` and `indexer.dynamic.lookup` at module level (live path symbols) |
| **Python import / package load** | `artifact_loader.py` imports `phase_label_at`, `season_label_at` from `indexer.dynamic.indexer` |
| **Default server startup behavior** | `SETTINGS.mode` defaults to `"live"` (`calendar_settings.py:71`); without `ORACLE_CALENDAR_MODE=artifact`, all calendar HTTP routes use live pipeline |
| **Legacy artifact bundles** | Missing `registry.json` / `temporal_index.json` → `load_frozen_artifact` raises |
| **Any caller of `api.cache`** | Raises in artifact mode (not audited HTTP routes, but API surface exists) |
| **Artifact compilation in packaged app** | `compile_calendar_artifact` removed — cannot rebuild bundles in app (expected for runtime-only package) |
| **Dev/certification tooling** | Phase 14 SWAS row compare, diagnostics scripts — require live pipeline |

---

## Question 7 — Singleton Audit

| Singleton | Location | Created when | Mode resolution |
|-----------|----------|--------------|-----------------|
| Server calendar API | `api/server.py:46` `_calendar_api = CalendarQueryAPI()` | **Module import** (server startup) | `resolve_calendar_mode()` → env → `SETTINGS.mode` |
| COSMOLOGY AST API | `ast_oracle_time.py:32` `_calendar_api()` `@lru_cache` | **First** `resolve_ast_oracle_calendar` call | Same resolution, potentially **later** than server singleton |

### Classification

| Question | Assessment |
|----------|------------|
| **Architectural issue?** | **YES** — duplicate `CalendarQueryAPI` instances; calendar HTTP and Observatory AST do not share one provider |
| **Affects artifact correctness?** | **Only if modes diverge** — both read same env/SETTINGS at construction time under normal startup; diverge if env changes between server import and first AST call, or if one path passes explicit `mode=` and the other does not |
| **Affects packaging readiness?** | **YES (configuration)** — server singleton pins mode at import; packaged app must set `ORACLE_CALENDAR_MODE` **before** `api.server` import |
| **Implementation detail only?** | **Partially** — functionally tolerable when env is stable; architecturally impure |

**Current behavior:** Neither singleton passes explicit `mode=`; both depend on `ORACLE_CALENDAR_MODE` / `SETTINGS.mode`.

---

## Packaging Readiness Matrix

| Dimension | Status | Notes |
|-----------|--------|-------|
| Runtime compute-free artifact paths | **READY** | No indexer/SWAS/engine execution on audited paths |
| Frozen data completeness for audited APIs | **READY** | All capabilities answered from bundle files |
| AST boundary isolation | **READY** | COSMOLOGY uses `ast_calendar_at` only |
| Mode configuration | **GAP** | Default `live`; requires env var for packaged app |
| Physical module exclusion | **NOT READY** | Import graph retains live calendar modules |
| Singleton consolidation | **GAP** | Two independent `CalendarQueryAPI` instances |
| Boundary test certification | **GAP** | Limited artifact-specific transition tests |
| Legacy artifact format | **GAP** | Requires v2 purity bundle |
| COSMOLOGY package dependency | **BY DESIGN** | Observatory AST requires CALENDAR runtime + artifact files |

---

## Complete Gap List (for Executive Answer)

1. **Import graph still references live calendar modules** (`CalendarLiveEngine`, indexer packages, `ast_calendar.py` live imports) — physical removal from distribution would break imports even if artifact mode never executes them.

2. **Default mode is `live`** in `SETTINGS.mode` — packaged runtime must set `ORACLE_CALENDAR_MODE=artifact` before server module load.

3. **Duplicate `CalendarQueryAPI` singletons** (`api/server.py` vs `ast_oracle_time.py`) — mode pinned independently; packaging must ensure consistent env at both construction times.

4. **`CalendarQueryAPI.cache` / `.registry` / `.calendar_registry` still exist** — raise in artifact mode; footgun for future callers.

5. **Frozen snapshot/lookup still imports indexer module code** (`phase_label_at`, `season_label_at`, live-only lookup imports in `ast_calendar.py`) — not indexer *execution*, but code-level coupling remains.

6. **Artifact-mode boundary transition tests are sparse** — navigate year, epoch/month/year edges not explicitly certified in artifact-only tests.

7. **Purity bundle required** — pre-18D.3 artifacts without `registry.json` / `temporal_index.json` fail load.

8. **`swas_snapshot.json` not used for user runtime** — acceptable; certification-only.

9. **COSMOLOGY remains dependent on CALENDAR package** for AST date (by design after 18D.4 — boundary isolation, not removal).

10. **Observatory ephemeris still requires `CosmicEngine`** — outside calendar artifact scope but required for full Observatory tab.

11. **Phase 6 HTTP contract tests run in live mode** — artifact-mode HTTP integration certification is thinner than live-mode suite.

12. **`CalendarQueryAPI` references `CalendarLiveEngine` in constructor signature** without explicit import in module — latent issue if `_builder` accessed (not on audited artifact paths).

---

## Files Referenced (audit sources)

| Path | Relevance |
|------|-----------|
| `api/server.py` | Calendar HTTP routes, server singleton |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | AST singleton, public API delegation |
| `CALENDAR/api/CalendarQueryAPI.py` | Public query surface |
| `CALENDAR/api/ast_calendar.py` | Live + frozen AST resolution |
| `CALENDAR/provider/panels/artifact_provider.py` | Artifact overrides |
| `CALENDAR/provider/artifact_loader.py` | Frozen load + temporal lookups |
| `CALENDAR/provider/artifact_disk.py` | Artifact backend |
| `CALENDAR/config/calendar_settings.py` | Default mode |
| `CALENDAR/provider/factory.py` | Mode resolution |
| `AstroApp/src/lib/calendarApi.ts` | React calendar HTTP client |

---

*End of Phase 18D.5.A read-only artifact completeness audit. No recommendations. No fixes.*
