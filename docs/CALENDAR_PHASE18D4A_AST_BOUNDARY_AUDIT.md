# Phase 18D.4.A — AST Calendar Boundary Audit (Read-Only)

**Date:** 2026-06-01  
**Phase tag:** 18D.4.A  
**Status:** Read-only forensic audit — no code changes

---

## Scope

Determine how Observatory AST date resolution (`ast_oracle_calendar`) behaves today and whether it respects CALENDAR mode selection after Phase 18D.3 artifact purity.

**Audited endpoint:** `GET /cosmology/live`  
**Primary AST resolver:** `COSMOLOGY/output/view_model/ast_oracle_time.py`

---

## Section 1 — Entry Point Trace

### HTTP entry

| Step | Location | Function / action |
|------|----------|-------------------|
| 1 | `api/server.py:69` | Route `@app.get("/cosmology/live")` |
| 2 | `api/server.py:70` | `get_cosmology_live(t, include_direct, include_derived)` |
| 3 | `api/server.py:88–90` | If `t is None`: `t = mayan_seconds_since_epoch(datetime.now(timezone.utc))` (`COSMOLOGY.time.atomic_time`) |
| 4 | `api/server.py:91` | `output = build_live_output(_engine, t)` |
| 5 | `api/server.py:92–96` | `return live_output_to_dict(output, include_direct=..., include_derived=...)` |

**Note:** `api/server.py:46` defines `_calendar_api = CalendarQueryAPI()` for `/calendar/*` routes only. It is **not** used by `GET /cosmology/live`.

### COSMOLOGY pipeline (`COSMOLOGY/output/pipeline.py`)

| Step | Function | Action |
|------|----------|--------|
| 6 | `build_live_output(engine, t)` | Orchestrates Direct → Derived → ViewModel |
| 7 | `collect_direct_metrics(engine, t)` | `COSMOLOGY/output/direct/collector.py` — ephemeris / time scales at `t`; sets `DirectMetrics.t` (= `ast_mayan_atomic_s`) |
| 8 | `build_derived_metrics(direct)` | `COSMOLOGY/output/derived/builder.py` |
| 9 | `build_view_model(direct, derived)` | `COSMOLOGY/output/view_model/builder.py` |
| 10 | `build_observatory_sections(direct, derived)` | `COSMOLOGY/output/view_model/observatory_sections.py:128` |
| 11 | `_build_astronomy_platform(direct, derived, time_scales)` | `observatory_sections.py:102` |
| 12 | `build_astronomy_platform(...)` | `COSMOLOGY/output/view_model/astronomy_sections.py:528` |
| 13 | `resolve_ast_oracle_calendar(ast_mayan_atomic_s)` | `COSMOLOGY/output/view_model/ast_oracle_time.py:39` |

### AST date resolution (`ast_oracle_time.py`)

| Step | Function | Action |
|------|----------|--------|
| 14 | `_calendar_api()` | Lazy singleton `CalendarQueryAPI()` (`ast_oracle_time.py:32–36`, `@lru_cache(maxsize=1)`) |
| 15 | `api.cache` | `CalendarQueryAPI.cache` → `panel_provider.cache` (`CalendarQueryAPI.py:67–68`) |
| 16 | *(live mode)* | `LivePanelProvider` → `MemoryCacheBackend.cache` → `CalendarLiveEngine.load_cache_from_graphs()` if cache unset (`memory_cache.py:40–43`) |
| 17 | *(artifact mode, post-18D.3)* | `ArtifactPanelProvider.cache` → **raises** `ArchitectureViolationError` / `RuntimeError` (`artifact_provider.py`, `artifact_disk.py`) |
| 18 | `cache.calendar_registry`, `cache.dynamic_registry` | Read indexer-built registries (`ast_oracle_time.py:43–44`) |
| 19 | `calendar_day_containing(calendar, mayan_atomic_s)` | `CALENDAR/indexer/calendar/lookup.py:35` — linear scan of `calendar_registry.calendar_days` |
| 20 | `SIGN_NAMES.index(day.zodiac_sign.lower()) + 1` | Month from zodiac sign label (`ast_oracle_time.py:52–55`) |
| 21 | `calendar_solar_year_index_at(dynamic, mayan_atomic_s, calendar_registry=calendar)` | `CALENDAR/indexer/dynamic/lookup.py:61` |
| 22 | `AstOracleCalendar(day=..., month=..., year=...)` | `ast_oracle_time.py:65` |
| 23 | `ast_calendar.to_dict()` | Embedded in astronomy platform (`astronomy_sections.py:567`) |

### Response assembly

| Step | Function | Action |
|------|----------|--------|
| 24 | `build_astronomy_platform` return | `mayan_atomic.ast_oracle_calendar` dict or `null` |
| 25 | `build_observatory_sections` | `observatory.astronomy` + `observatory.astrology` (astrology reuses astronomy curation) |
| 26 | `build_view_model` | `ViewModel.observatory` populated |
| 27 | `live_output_to_dict` | `pipeline.py:40` |
| 28 | `view_model_to_dict(output.view_model)` | `COSMOLOGY/output/view_model/serialize.py:11` |
| 29 | HTTP response | JSON path: `view_model.observatory.astronomy.mayan_atomic.ast_oracle_calendar` |

### Astrology mirror path

| Step | Function | Action |
|------|----------|--------|
| A1 | `_build_astrology_platform` | `observatory_sections.py:118` |
| A2 | `build_astrology_platform(astronomy)` | `astrology_sections.py` — prunes astronomy; retains `ast_oracle_calendar` in `mayan_atomic` |
| A3 | Response path | `view_model.observatory.astrology.mayan_atomic.ast_oracle_calendar` |

---

## Section 2 — Calendar Dependency Trace

All CALENDAR imports in `COSMOLOGY/output/view_model/ast_oracle_time.py`:

| File imported | Symbol | Purpose | Classification |
|---------------|--------|---------|----------------|
| `CALENDAR/events/cycles/solar_zodiac.py` | `SIGN_NAMES` | Map `day.zodiac_sign` → month index (1–12) | **Documentation / ontology constant** (static tuple; no runtime graph load) |
| `CALENDAR/indexer/calendar/lookup.py` | `calendar_day_containing` | Find `CalendarDayInstance` whose half-open interval contains `mayan_atomic_s` | **Indexer access** (operates on `CalendarRegistry.calendar_days`) |
| `CALENDAR/indexer/dynamic/lookup.py` | `calendar_solar_year_index_at` | Resolve Aevaran solar year index at `mayan_atomic_s` | **Indexer access** (operates on `DynamicCycleRegistry` + optional epoch segment) |
| `CALENDAR/api/CalendarQueryAPI.py` | `CalendarQueryAPI` | Obtain `api.cache` with `calendar_registry` and `dynamic_registry` | **Provider access** (indirect — uses `PanelProvider.cache`, not panel/temporal APIs) |

**TYPE_CHECKING-only import:** `CalendarQueryAPI` (same module, compile-time hint only).

### Transitive dependencies (live mode, first AST resolve)

When `api.cache` is first accessed in **live** mode, `MemoryCacheBackend` triggers:

| Component | Classification |
|-----------|----------------|
| `CalendarLiveEngine.load_cache_from_graphs()` | **Live engine access** |
| `DynamicCycleIndexer` / `CalendarIndexer` | **Indexer access** |
| `CalendarProjector` | **Projection** (structure build, not used by AST resolver directly) |
| EVENT_GRAPHS load | **Graph / event system** |

AST resolution does **not** call: `calendar_snapshot`, `resolve_now`, `get_month_panel`, `FrozenArtifactBundle`, or `temporal_index.json`.

---

## Section 3 — Mode Awareness Audit

### Mode resolution chain (when `CalendarQueryAPI()` is constructed)

```
CalendarQueryAPI.__init__(mode=None, ...)
  → create_panel_provider(mode=None, ...)
    → resolve_calendar_mode(mode=None)
        1. explicit mode arg → None (skipped)
        2. ORACLE_CALENDAR_MODE env → if set
        3. SETTINGS.mode → calendar_settings.py (default "live")
    → LivePanelProvider | ArtifactPanelProvider
```

`ast_oracle_time._calendar_api()` calls `CalendarQueryAPI()` with **no** `mode`, `env`, or `artifact_id` override.

### Question A — Does AST date resolution read `SETTINGS.mode`?

**Indirectly — yes, conditionally.**

- `ast_oracle_time.py` does not import `SETTINGS`.
- `CalendarQueryAPI()` → `create_panel_provider` → `resolve_calendar_mode` → reads `CALENDAR/config/calendar_settings.py` `SETTINGS.mode` **only when** `ORACLE_CALENDAR_MODE` is unset.

### Question B — Does AST date resolution respect `ORACLE_CALENDAR_MODE`?

**Indirectly — yes, at `CalendarQueryAPI` construction time only.**

- `resolve_calendar_mode` checks `ORACLE_CALENDAR_MODE` before `SETTINGS.mode`.
- `_calendar_api()` is `@lru_cache(maxsize=1)` — mode is fixed on **first** call to `resolve_ast_oracle_calendar` in the process lifetime.
- AST resolver does not re-read env on subsequent calls.

### Question C — When `ORACLE_CALENDAR_MODE=artifact`, what path runs?

**Intended factory path:**

```
resolve_ast_oracle_calendar(t)
  → _calendar_api()
  → CalendarQueryAPI()
  → create_panel_provider(mode=None, env reads ORACLE_CALENDAR_MODE=artifact)
  → ArtifactPanelProvider
  → ArtifactDiskBackend
  → load_frozen_artifact()  [at provider init — JSON only]
```

**Actual AST data path (differs from panel/temporal APIs):**

```
resolve_ast_oracle_calendar(t)
  → api.cache                    ← NOT frozen bundle
  → ArtifactPanelProvider.cache  ← raises (Phase 18D.3)
```

AST resolution **does not** call:

- `ArtifactPanelProvider.calendar_snapshot`
- `frozen_calendar_snapshot` / `temporal_index.json`
- `FrozenArtifactBundle.registry` (precomputed summary)
- `get_month_panel`

**Conclusion for artifact mode:** Factory selects `ArtifactPanelProvider`, but AST resolution **bypasses** frozen artifact read models and fails (or would have used indexer cache pre-18D.3) on `api.cache`.

---

## Section 4 — Runtime Classification

### Classification: **C — Hybrid**

**Why not A (artifact-safe):**

- AST resolver does not use `ArtifactPanelProvider` frozen APIs.
- Uses `api.cache` + indexer lookup functions on `calendar_registry` / `dynamic_registry`.
- In artifact mode post-18D.3, `cache` is forbidden — not artifact-safe.

**Why not pure B:**

- `CalendarQueryAPI` **can** construct `ArtifactPanelProvider` when `ORACLE_CALENDAR_MODE=artifact`.
- Mode selection machinery exists and is invoked.
- Behavior splits: provider type follows mode; AST data path always demands indexer registries via `cache`.

**Hybrid summary:**

| Aspect | Behavior |
|--------|----------|
| Entry to CALENDAR | `CalendarQueryAPI` singleton |
| Mode selection | Via `resolve_calendar_mode` (env / SETTINGS) |
| PanelProvider used for AST | Only as `cache` accessor — not temporal/panel methods |
| Data source (live default) | Indexer-built `CalendarRegistry` + `DynamicCycleRegistry` |
| Data source (artifact mode) | **Broken** — `cache` raises; frozen bundle unused |

---

## Section 5 — Packaging Readiness

### Assumption

Packaged app contains: COSMOLOGY, Observatory UI, frozen calendar artifact bundle.  
Packaged app does **not** contain: `CalendarLiveEngine`, indexers, SWAS, projection builders, graph generation.

### Would Observatory AST date still work?

**NO**

**Precise reasons:**

1. `resolve_ast_oracle_calendar` requires `api.cache.calendar_registry` and `api.cache.dynamic_registry` — full indexer materializations (`ast_oracle_time.py:42–46`).

2. In live mode, those registries are produced only by `CalendarLiveEngine.load_cache_from_graphs()` → indexers → EVENT_GRAPHS (`memory_cache.py:40–43`).

3. In artifact mode (post-18D.3), `api.cache` raises before any registry is available (`ArtifactPanelProvider.cache`).

4. AST resolver does not read `registry.json`, `temporal_index.json`, or `FrozenArtifactBundle` — the Phase 18D.3 frozen tables that could substitute for indexer registries.

5. `calendar_day_containing` requires iterating `calendar_registry.calendar_days` — a structure not exposed to COSMOLOGY through artifact purity APIs.

6. `SIGN_NAMES` alone is insufficient; day ordinal and solar year still require indexer registry data.

---

## Section 6 — Remaining Boundary Violations

CALENDAR symbols **reachable** from `GET /cosmology/live` (via `resolve_ast_oracle_calendar` and live-cache initialization):

| Import / runtime reach | Classification |
|------------------------|----------------|
| `CALENDAR.api.CalendarQueryAPI` | **Packaging blocker** (gateway to live cache / mode split) |
| `CALENDAR.indexer.calendar.lookup.calendar_day_containing` | **Packaging blocker** |
| `CALENDAR.indexer.dynamic.lookup.calendar_solar_year_index_at` | **Packaging blocker** |
| `CALENDAR.events.cycles.solar_zodiac.SIGN_NAMES` | **Required** (static sign-name table; no computation) |
| `CalendarLiveEngine.load_cache_from_graphs` (transitive, live mode) | **Packaging blocker** |
| `DynamicCycleIndexer` / `CalendarIndexer` (transitive, live mode) | **Packaging blocker** |
| EVENT_GRAPHS load (transitive, live mode) | **Packaging blocker** |

**Not reached from `/cosmology/live` after Phase 18D.3:**

| Component | Note |
|-----------|------|
| `CALENDAR/provider/artifact_loader.py` | Not imported by COSMOLOGY |
| `FrozenArtifactBundle` | Not used by AST path |
| `temporal_index.json` | Not used by AST path |
| `ArtifactPanelProvider.calendar_snapshot` | Not called |
| SWAS / `build_month_panel` / `render_month_panel` | Not on AST path |
| `api/server.py` `_calendar_api` | Separate `/calendar/*` surface only |

---

## Section 7 — Executive Answers

| Question | Answer |
|----------|--------|
| **Does Observatory AST date currently honor CALENDAR mode selection?** | **Partially.** `CalendarQueryAPI` honors `ORACLE_CALENDAR_MODE` / `SETTINGS.mode` at construction, but AST resolution does not use mode-appropriate read APIs. In artifact mode it fails on `cache`; in live mode it always uses the live indexer cache. |
| **Does it use `ArtifactPanelProvider` when artifact mode is active?** | **Constructs it — does not use it for AST data.** Factory returns `ArtifactPanelProvider`, but resolver immediately accesses forbidden `cache`, not frozen bundle or temporal index. |
| **Does it ever touch `CalendarLiveEngine` after Phase 18D.3?** | **Yes in live mode (default).** `api.cache` → `MemoryCacheBackend` → `load_cache_from_graphs()`. **No in artifact mode** — fails before engine; artifact load path itself does not use the engine. |
| **Can COSMOLOGY be packaged with only frozen calendar artifacts?** | **No** — AST date resolution requires indexer-built registries or an equivalent not yet wired from frozen artifacts. |
| **What exact code path remains for Phase 18D.4?** | `COSMOLOGY/output/view_model/ast_oracle_time.py` — specifically `resolve_ast_oracle_calendar`, `_calendar_api()`, and its use of `api.cache` + `CALENDAR/indexer/*/lookup.py` instead of artifact-safe frozen temporal/registry reads via `PanelProvider` or `FrozenArtifactBundle`. |

---

## Appendix — File Reference Index

| Path | Role in AST path |
|------|------------------|
| `api/server.py` | HTTP route; no direct CALENDAR import on cosmology path |
| `COSMOLOGY/output/pipeline.py` | Pipeline orchestration |
| `COSMOLOGY/output/direct/collector.py` | Produces `ast_mayan_atomic_s` (= `direct.t`) |
| `COSMOLOGY/output/derived/builder.py` | Derived metrics |
| `COSMOLOGY/output/view_model/builder.py` | ViewModel assembly |
| `COSMOLOGY/output/view_model/observatory_sections.py` | Calls astronomy platform |
| `COSMOLOGY/output/view_model/astronomy_sections.py` | Calls `resolve_ast_oracle_calendar` |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | **AST boundary crossover** |
| `CALENDAR/api/CalendarQueryAPI.py` | Shared API; mode at init |
| `CALENDAR/config/calendar_settings.py` | `SETTINGS.mode` default `"live"` |
| `CALENDAR/provider/factory.py` | `resolve_calendar_mode` |
| `CALENDAR/provider/panels/factory.py` | `create_panel_provider` |
| `CALENDAR/provider/panels/live_provider.py` | Live `cache` backend |
| `CALENDAR/provider/panels/artifact_provider.py` | Artifact `cache` forbidden |
| `CALENDAR/provider/memory_cache.py` | `load_cache_from_graphs` on cache access |
| `CALENDAR/provider/artifact_loader.py` | **Not on AST path** |

---

*End of Phase 18D.4.A read-only audit. No recommendations. No fixes.*
