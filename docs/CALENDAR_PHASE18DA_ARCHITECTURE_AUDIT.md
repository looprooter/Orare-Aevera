# Phase 18D.A — Calendar Architecture Audit (Read-Only)

**Date:** 2026-06-01  
**Phase tag:** 18D.A  
**Mode:** Forensic architecture audit — documentation only  
**Purpose:** Exhaustive documentation of the **current** CALENDAR runtime architecture to enable a future refactor separating Developer Live Calendar Pipeline from Artifact-Based Calendar Pipeline **without behavior change**.

---

## Executive Summary (Section 9 preview)

| Question | Answer |
|----------|--------|
| **Q1:** Does Calendar UI depend on CALENDAR build internals at runtime? | **Yes (indirectly).** React UI is HTTP-only, but the API server **always** loads indexers/registries — even in artifact mode. Live mode additionally runs SWAS + `calendar_ui_v1` render per panel request. |
| **Q2:** Can Calendar UI operate purely from artifacts today? | **Partially.** Month panels can be served from pre-baked JSON (`artifact` mode), but `load_calendar_artifact()` still runs full indexer pipeline from EVENT_GRAPHS; `resolve_now`, `registry_summary`, and enrichment still need registries. |
| **Q3:** Modules blocking packaging if build internals removed? | `CalendarLiveEngine`, both indexers, SWAS reconciler, `build_month_panel` → `calendar_ui_v1`, event graph loader, `EventResolver` (for graph generation), `compile_calendar_artifact` |
| **Q4:** Intentional dependencies to keep? | CALENDAR → COSMOLOGY time/state (resolver, `now_mayan_atomic_s`); AstroApp TS → HTTP API; frozen EVENT_GRAPHS + artifact bundles as data |
| **Q5:** Minimum change for Developer vs Packaged modes? | **Developer:** keep current `live` provider path. **Packaged:** serve month panels + registry snapshot + temporal lookup tables from artifact **without** re-running indexers at load; move renderer out of `CALENDAR/api` inversion; optional separate thin read API |

---

## Section 1 — Directory Map

### 1.1 Top-level tree (production + archive collapsed)

```
Oracle_LLM/
├── api/                          # HTTP gateway (COSMOLOGY + CALENDAR endpoints)
├── COSMOLOGY/                    # Engine (upstream of CALENDAR)
├── CALENDAR/                     # Calendar subsystem (~116 Python modules + ~890 JSON data files)
│   ├── api/                      # CalendarQueryAPI, month_panel, navigation, enrichment
│   ├── config/                   # SETTINGS (mode, lineage axes)
│   ├── events/
│   │   ├── cycles/               # Static cycle definitions (no timestamps)
│   │   ├── resolver/             # EventResolver → COSMOLOGY state_at
│   │   └── graphs/               # Immutable JSON event ledgers + generator
│   ├── indexer/
│   │   ├── dynamic/              # DynamicCycleIndexer (astronomical windows)
│   │   └── calendar/             # CalendarIndexer (SI-days, anchor map)
│   ├── specifier/                # Calendar grammar + alignment rules (policy)
│   ├── swas_reconciler/          # Solar-week assignment (v1/v2/v3 ECL)
│   ├── projection/               # Panel/month projection (presentation grouping)
│   ├── state/                    # CalendarCache, compiled_cache, temporal_state
│   ├── models/
│   │   ├── calendar_live/        # CalendarLiveEngine (full pipeline)
│   │   └── artifacts/          # compile/load/write + calendar_v1-1-12 bundle
│   ├── provider/                 # live vs artifact factory
│   ├── validation/               # Forensic audits (not request path)
│   ├── legacy/                   # Empty placeholder
│   ├── reference/                # Empty placeholder
│   └── _archive/                 # [ARCHIVE] deprecated shims, forensics (22 files)
├── AstroApp/
│   ├── src/                      # Expo React UI (HTTP only for calendar)
│   └── calendar_ui_v1/           # Python month-panel renderer (server-side)
├── CALENDAR_UI_GRID_ADAPTER/     # Shared 9-column grid constants
└── scripts/                      # build_calendar_artifact.py, graph generation, audits
```

### 1.2 CALENDAR top-level modules

| Module | Purpose | Primary inputs | Primary outputs | Runtime / Build |
|--------|---------|--------------|-----------------|-----------------|
| **api** | Read-only query surface for UI/HTTP | `CalendarProvider`, `mayan_atomic_s`, zodiac indices | Month panels, snapshots, registry summary | **Runtime** |
| **config** | Unified settings authority | Developer-edited `SETTINGS`; env `ORACLE_CALENDAR_MODE` | `mode`, lineage IDs (`calendar_v1-1-12`) | **Config** (import-time) |
| **events/cycles** | Static astronomical geometry | None (constants) | `StaticCycle`, boundary definitions | **Build-time policy** |
| **events/resolver** | Boundary root solver | `CosmicState(t)` via COSMOLOGY | `BoundaryEvent` with `mayan_atomic_s` | **Build** (graph gen) + **runtime** (live solve if invoked) |
| **events/graphs** | Immutable event archive | Resolver output | JSON per cycle (`seasonal`, `lunar_phase`, `solar_zodiac`) | **Build** (write) + **Runtime** (read) |
| **indexer/dynamic** | Astronomical grouping | Event graphs | `DynamicCycleRegistry` | **Both** |
| **indexer/calendar** | Structure truth (SI-days, anchors) | Dynamic registry + graphs + specifier | `CalendarRegistry` | **Both** |
| **specifier** | Calendar grammar (no timestamps) | Frozen constants | `CalendarSpecification`, alignment rules | **Build-time policy** |
| **swas_reconciler** | Lunar-week reconciliation | Registry + graphs | `SwasWeekModel`, `EclProjectionModel` | **Runtime** (live); precompiled in artifact |
| **projection** | Presentation grouping | Registries + SWAS models | `PanelProjectionMap`, `MonthProjection` | **Runtime** (live); baked in artifact panels |
| **state** | Output layer / memoization | Pipeline intermediates | `CalendarCache`, `CompiledCalendarCache`, `TemporalState` | **Runtime** |
| **models/calendar_live** | Full pipeline orchestration | Event graphs, optional `state_at` | `CalendarCache` | **Runtime** + **artifact compiler driver** |
| **models/artifacts** | Frozen bundles | Live pipeline output | `manifest.json`, `index.json`, `month_panels/*.json` | **Build** (compile) + **Runtime** (load) |
| **provider** | Mode selection (`live` \| `artifact`) | SETTINGS / env | `MemoryCacheBackend` or `ArtifactDiskBackend` | **Runtime** |
| **validation** | Certification / forensic audits | Pipeline outputs | Audit JSON | **Build / CI only** |
| **_archive** | Deprecated code | — | Forensic references | **Not production** |

### 1.3 AstroApp calendar-related paths

| Path | Purpose | Inputs | Outputs | Runtime / Build |
|------|---------|--------|---------|-----------------|
| `AstroApp/src/app/calendar.tsx` | Calendar tab screen | HTTP JSON (`CalendarMonthPanel`, registry) | Rendered grid + inspector | **Runtime** (client) |
| `AstroApp/src/lib/calendarApi.ts` | HTTP client | `getApiBaseUrl()` | Typed API responses | **Runtime** |
| `AstroApp/src/lib/calendarPresentation.ts` | Client formatting (AST date from panel cells) | Panel cells, `mayan_atomic_s` | Display strings | **Runtime** (presentation) |
| `AstroApp/src/components/Calendar*.tsx` | Grid, header, inspector | API panel dict | UI | **Runtime** |
| `AstroApp/calendar_ui_v1/` | **Python** 9-column canon renderer | `CalendarRegistry`, SWAS models, projections | Month panel dict | **Runtime** (server, live path) |
| `AstroApp/calendar_ui_v1_diagnostics/` | Snapshot diff tooling | `CalendarQueryAPI` | Reports | **Dev / CI** |

### 1.4 api/ calendar integration

| File | Role |
|------|------|
| `api/server.py` | Singleton `_calendar_api = CalendarQueryAPI()`; exposes `/calendar/*` |

### 1.5 COSMOLOGY integrations (calendar-relevant)

| Path | Role in calendar stack |
|------|------------------------|
| `COSMOLOGY/time/atomic_time.py` | `mayan_seconds_since_epoch` — shared time axis |
| `COSMOLOGY/core/state.py` | `CosmicState` — resolver input |
| `COSMOLOGY/compute_state` | Default `state_at` for event graph generation |
| `COSMOLOGY/utils/math.py` | `normalize_degrees` in cycle position helpers |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | **Crossover:** Observatory AST calendar via CALENDAR indexers |

### 1.6 Archive folders (collapsed)

| Path | Contents | Production relevance |
|------|----------|---------------------|
| `CALENDAR/_archive/legacy_models/` | `calendar_v1` shim → `calendar_live` | None |
| `CALENDAR/_archive/legacy_graphs/` | Byte-identical copy of `event_graph_v1-1` | None |
| `CALENDAR/_archive/phase11_forensics/` | SWAS audit scripts | CI / forensic |
| `CALENDAR/_archive/deprecated_reconcilers/` | Superseded boundary optimizer | Migration only |
| `CALENDAR/_archive/synthesizer_shims/` | Old partitioning re-export | None |
| `CALENDAR/_archive/shadow_audits/` | Rule C exhaustion shadow | Forensic |

---

## Section 2 — Calendar Build Pipeline

### 2.1 Offline build path (event graphs → artifact)

```
[BUILD] scripts/generate_event_graphs.py (and phase scripts)
  └─ EventResolver.solve_next_event(cycle, boundary, t_after)
       ├─ get_static_cycle(cycle_id)           [events/cycles/registry.py]
       ├─ residual_for_boundary(state_at, ...)  [events/resolver/boundary_conditions.py]
       │    └─ CosmicState from COSMOLOGY.compute_state(t)
       └─ solve_root(...)                     [events/resolver/solver.py]
  └─ write_event_graph(cycle_id, events)      [events/graphs/storage.py]
       └─ CALENDAR/events/graphs/event_graph_v1-1/{seasonal,lunar_phase,solar_zodiac}.json

[BUILD] scripts/build_calendar_artifact.py
  └─ compile_calendar_artifact(artifact_id)   [models/artifacts/compile.py]
       ├─ CalendarLiveEngine(graphs_base)
       ├─ engine.load_cache_from_graphs(precompile_swas=True)
       │    ├─ read_event_graph × PRIMARY_CYCLES
       │    ├─ DynamicCycleIndexer.index(event_graphs)
       │    ├─ CalendarIndexer.index(dynamic, event_graphs)
       │    ├─ CalendarProjector.project(dynamic)
       │    └─ build_compiled_cache(calendar_registry, event_graphs)
       │         ├─ build_swas_week_model()      [swas_reconciler/week_builder.py]
       │         ├─ apply_swas_v2_reconciliation()
       │         ├─ apply_swas_v3_ecl()
       │         └─ build_panel_projection()     [projection/panel_projection.py]
       └─ for zw in range(window_count):
            build_month_panel(...)               [api/month_panel.py]
              ├─ render_month_panel()            [AstroApp/calendar_ui_v1/renderer.py]
              └─ enrich_month_panel()            [api/panel_enrichment.py]
  └─ write_calendar_artifact(artifact)
       ├─ manifest.json
       ├─ index.json
       └─ month_panels/0000.json … 0443.json
```

### 2.2 Live engine internal build (`CalendarLiveEngine`)

**File:** `CALENDAR/models/calendar_live/builder.py`

| Step | Function | Package |
|------|----------|---------|
| 1 | `load_primary_graphs()` → `read_event_graph` × 3 | `events/graphs/storage.py` |
| 2 | `DynamicCycleIndexer.index(event_graphs)` | `indexer/dynamic/indexer.py` |
| 3 | `CalendarIndexer.index(dynamic, event_graphs)` | `indexer/calendar/indexer.py` |
| 4 | `CalendarProjector.project(dynamic)` | `projection/dynamic_projector.py` |
| 5 | `CalendarCache(...)` assembled | `state/cache.py` |
| 6 | (optional) `build_compiled_cache(...)` | `state/compiled_cache.py` |

### 2.3 Diagram — Calendar Build Pipeline

```mermaid
flowchart TB
  subgraph COSMOLOGY_IN["COSMOLOGY inputs"]
    CS["compute_state(t) → CosmicState"]
    MAT["mayan_seconds_since_epoch"]
  end

  subgraph GRAPH_BUILD["Event graph generation (offline)"]
    ER["EventResolver.solve_next_event"]
    WEG["write_event_graph"]
    EG[("EVENT_GRAPHS JSON<br/>seasonal · lunar_phase · solar_zodiac")]
  end

  subgraph INDEX["Calendar transforms"]
    DCI["DynamicCycleIndexer.index"]
    CI["CalendarIndexer.index"]
    CP["CalendarProjector.project"]
    BCC["build_compiled_cache"]
    SWAS["SWAS v1→v2→v3 ECL"]
    PP["build_panel_projection"]
  end

  subgraph RENDER["Panel materialization"]
    BMP["build_month_panel"]
    UI["calendar_ui_v1.render_month_panel"]
    ENR["enrich_month_panel"]
  end

  subgraph OUT["Artifact outputs"]
    MAN["manifest.json"]
    IDX["index.json"]
    MP[("month_panels/*.json<br/>444 panels")]
  end

  CS --> ER --> WEG --> EG
  EG --> DCI --> CI --> CP
  CI --> BCC --> SWAS --> PP
  PP --> BMP --> UI --> ENR --> MP
  BMP --> MAN
  BMP --> IDX
  MAT -.->|"horizon bounds"| EG
```

---

## Section 3 — Live Calendar Pipeline

### 3.1 User opens Calendar tab — end-to-end trace

```
[CLIENT] AstroApp/src/app/_layout.tsx
  └─ Tab "calendar" → calendar.tsx (CalendarScreen)

[CLIENT] calendar.tsx — on mount (parallel)
  ├─ fetchCalendarNow()          [lib/calendarApi.ts]
  │    └─ GET /calendar/now
  └─ fetchCalendarRegistry()     [lib/calendarApi.ts]
       └─ GET /calendar/registry

[SERVER] api/server.py
  ├─ calendar_now() → _calendar_api.resolve_now()
  └─ calendar_registry() → _calendar_api.registry_summary()

[SERVER] CALENDAR/api/CalendarQueryAPI.py
  ├─ __init__ → create_calendar_provider()  [provider/factory.py]
  │    └─ mode=live (default) → MemoryCacheBackend
  │
  ├─ resolve_now()
  │    ├─ now_mayan_atomic_s()
  │    │    └─ COSMOLOGY.time.atomic_time.mayan_seconds_since_epoch(utc_now)
  │    ├─ calendar_snapshot(t)
  │    │    ├─ provider.cache (lazy load_cache_from_graphs)
  │    │    ├─ temporal_state_at(cache, t)
  │    │    ├─ graph_lookup_snapshot(dynamic, graphs, t, calendar_registry)
  │    │    └─ zodiac_window_index_at(dynamic, t)
  │    └─ month_panel(zodiac_window_index)
  │         └─ MemoryCacheBackend.get_month_panel(zw)
  │              ├─ get_compiled_cache(cache)  [first panel: SWAS compile]
  │              └─ build_month_panel(...)
  │                   ├─ render_month_panel()  [AstroApp/calendar_ui_v1]
  │                   └─ enrich_month_panel()
  │
  └─ registry_summary()
       └─ reads cache.dynamic_registry + cache.calendar_registry

[CLIENT] calendar.tsx — render
  ├─ CalendarAstHeader(nowMayanAtomicS, nowPanel, registry)
  ├─ CalendarMonthPanelView(panel)  — maps lunar_weeks → cells (no structure math)
  └─ CalendarDayInspector(selectedDay)
```

### 3.2 Subsequent interactions

| User action | Client | Server method |
|-------------|--------|---------------|
| Prev/Next month | `navigateCalendarMonth` | `navigate_month` → `month_panel` |
| Year/month picker | `fetchCalendarMonth` | `month_panel(index)` |
| NOW button | `fetchCalendarNow` | `resolve_now()` |

### 3.3 Direct imports vs API calls

| Layer | Direct CALENDAR imports? | API calls? |
|-------|--------------------------|------------|
| `AstroApp/src/**` (React) | **No** | **Yes** — `/calendar/*` only |
| `api/server.py` | **Yes** — `CalendarQueryAPI` | N/A |
| `AstroApp/calendar_ui_v1/` | **Yes** — indexer + projection | Invoked only from server Python |

### 3.4 Live vs artifact at Calendar tab open

| Concern | Default (`live`) | `artifact` mode |
|---------|------------------|-----------------|
| **Mode selection** | `SETTINGS.mode = "live"` or unset env | `ORACLE_CALENDAR_MODE=artifact` |
| **EVENT_GRAPHS** | Read from disk at first cache load | Read at artifact load (same `load_cache_from_graphs`) |
| **Indexers** | Run on first request | **Still run** in `load_calendar_artifact()` |
| **SWAS compile** | Lazy on first `get_month_panel` | Skipped at request; pre-baked in panels |
| **Month panel layout** | **Live** `calendar_ui_v1` per request | **O(1)** JSON lookup |
| **`resolve_now` clock** | Live UTC → Mayan atomic | Same (always live clock) |
| **Registry summary** | From in-memory registries | From artifact-loaded cache |

**Classification for Calendar tab today:** **A) live generation** for month panels (default) + **C) both** at system level (artifact mode exists but is not default; artifact load still rebuilds indexers).

---

## Section 4 — Artifact Pipeline

### 4.1 Artifact files

**Promoted bundle:** `CALENDAR/models/artifacts/calendar_v1-1-12/`

| File | Purpose |
|------|---------|
| `manifest.json` | Identity: `artifact_id`, `event_graph_id`, engine versions, panel count, `compiled_cache_key` |
| `index.json` | Map `zodiac_window_index` → `month_panels/NNNN.json` |
| `month_panels/0000.json` … `0443.json` | Pre-rendered month panel dicts (444 windows) |

**Registry:** `CALENDAR/models/artifacts/registry.json` → current `calendar_v1-1-12`

**Staging (not promoted):** `calendar_v1-1-12_refresh/` — same layout

**Event graphs (upstream, not inside artifact folder):** `CALENDAR/events/graphs/event_graph_v1-1/*.json`

### 4.2 Generation

| Step | Location |
|------|----------|
| Allocate ID | `models/artifacts/registry.py` — `allocate_next_artifact_id()` |
| Compile | `models/artifacts/compile.py` — `compile_calendar_artifact()` |
| Write disk | `write_calendar_artifact()` |
| CLI entry | `scripts/build_calendar_artifact.py` |
| Promote | `scripts/promote_calendar_artifact.py` |

### 4.3 Readers

| Consumer | How |
|----------|-----|
| `ArtifactDiskBackend` | `load_calendar_artifact()` at provider init |
| `CalendarQueryAPI` (artifact mode) | `provider.get_month_panel(zw)` → dict lookup |
| Phase 14 certification | `validation/phase14_artifact_certification.py` |
| Tests | `test_calendar_phase12_compilation.py`, phase 14 tests |

### 4.4 Screens / endpoints consuming artifacts

| Endpoint / screen | Artifact usage |
|-------------------|----------------|
| `GET /calendar/month` | Panel JSON from artifact (artifact mode) |
| `GET /calendar/now` | Panel from artifact; snapshot still uses loaded cache |
| `GET /calendar/registry` | Registry from artifact-loaded cache |
| `GET /calendar/navigate/*` | Panel lookup |
| Expo Calendar tab | Consumes above via HTTP — **no direct artifact path** |

### 4.5 Code paths that bypass artifacts

| Path | Behavior |
|------|----------|
| Default `live` mode | Full indexer + SWAS + `calendar_ui_v1` every panel request (memoized SWAS) |
| `load_calendar_artifact()` | Rebuilds `CalendarCache` from EVENT_GRAPHS — **does not skip indexers** |
| `calendar_snapshot` / `resolve_now` | Never reads month_panels JSON; uses registries + `graph_lookup_snapshot` |
| Observatory `ast_oracle_time` | Separate path via `CalendarQueryAPI()` lazy singleton |
| Event graph generation scripts | Offline; not artifact consumption |

### 4.6 Diagram — Artifact lifecycle

```mermaid
flowchart LR
  subgraph GEN["Artifact Generation (offline)"]
    LIVE["CalendarLiveEngine<br/>precompile_swas=True"]
    BMP["build_month_panel × N"]
    WRITE["write_calendar_artifact"]
  end

  subgraph STORE["Artifact Storage"]
    MAN["manifest.json"]
    IDX["index.json"]
    PANELS[("month_panels/*.json")]
    REG["artifacts/registry.json"]
  end

  subgraph LOAD["Artifact Load (runtime)"]
    LCA["load_calendar_artifact"]
    LCG["load_cache_from_graphs<br/>(indexers still run)"]
    ADB["ArtifactDiskBackend"]
  end

  subgraph CONSUME["Artifact Consumption"]
    API["CalendarQueryAPI.get_month_panel"]
    HTTP["GET /calendar/month|now|navigate"]
    EXPO["AstroApp calendar.tsx"]
  end

  LIVE --> BMP --> WRITE --> MAN
  WRITE --> IDX
  WRITE --> PANELS
  WRITE --> REG

  MAN --> LCA
  IDX --> LCA
  PANELS --> LCA
  LCA --> LCG
  LCA --> ADB
  ADB --> API --> HTTP --> EXPO
```

---

## Section 5 — UI Dependency Analysis

### 5.1 CALENDAR → AstroApp

| Import | File | Classification | Chain |
|--------|------|----------------|-------|
| `render_month_panel` | `CALENDAR/api/month_panel.py` | **Architectural violation** (engine→UI) | `build_month_panel` → `AstroApp.calendar_ui_v1.renderer` |
| `render_month_panel` | `CALENDAR/validation/phase11_4_distribution_audit.py` | **Legacy** (audit only) | Forensic histogram |

**Production chain:**
```
CalendarQueryAPI.month_panel
  → MemoryCacheBackend.get_month_panel
    → build_month_panel
      → render_month_panel [AstroApp/calendar_ui_v1/renderer.py]
        → build_month_view [month_view.py]
          → build_month_projection [CALENDAR/projection/month_projection.py]
          → CALENDAR_UI_GRID_ADAPTER.build_fixed_month_grid
```

### 5.2 AstroApp → CALENDAR

| Import | File | Classification |
|--------|------|----------------|
| `CalendarRegistry` | `calendar_ui_v1/renderer.py` | **Required** (display types) |
| `build_month_projection` | `calendar_ui_v1/month_view.py` | **Required** (renderer parity) |
| `CalendarDayInstance`, `PanelProjectionMap` | `week_row_view.py`, `cell_view.py` | **Required** |
| `CalendarQueryAPI` | `calendar_ui_v1_diagnostics/*` | **Convenience** (dev tooling) |

**Bidirectional loop:**
```
CALENDAR/api/month_panel → AstroApp/calendar_ui_v1 → CALENDAR/projection/month_projection
```

### 5.3 AstroApp React (TypeScript) → CALENDAR

| File | Dependency | Classification |
|------|------------|----------------|
| `src/lib/calendarApi.ts` | HTTP only | **Required** (correct boundary) |
| `src/app/calendar.tsx` | `calendarApi` + types | **Required** |
| `src/lib/calendarPresentation.ts` | Client-side AST formatting from panel cells | **Required** (presentation; separate from Observatory AST path) |

**No Python imports in Expo src.**

### 5.4 Shared grid adapter

| Import | File | Classification |
|--------|------|----------------|
| `CALENDAR_UI_GRID_ADAPTER` | `AstroApp/calendar_ui_v1/month_view.py`, `layout_contract.py` | **Required** (9-column canon) |

---

## Section 6 — COSMOLOGY Dependency Analysis

### 6.1 CALENDAR → COSMOLOGY

| File | Import | Function / use | Classification |
|------|--------|----------------|----------------|
| `api/CalendarQueryAPI.py` | `mayan_seconds_since_epoch` | `now_mayan_atomic_s()` | **Required** |
| `models/calendar_live/builder.py` | `CosmicState` | Type for `state_at` callback | **Required** |
| `events/resolver/resolver.py` | `CosmicState`, `compute_state` | Event resolution | **Required** |
| `events/resolver/boundary_conditions.py` | `CosmicState` | Read ephemeris fields from state | **Required** |
| `events/resolver/solver.py` | `SECONDS_PER_DAY` | Root-finding step sizes | **Required** |
| `events/graphs/horizon.py` | `mayan_seconds_since_epoch` | Graph horizon end time | **Required** |
| `events/cycles/position.py` | `normalize_degrees`, `normalize_signed_degrees` | Circular geometry | **Required** |

**None of these import COSMOLOGY observatory or output pipeline.**

### 6.2 COSMOLOGY → CALENDAR

| File | Import | Function / use | Classification |
|------|--------|----------------|----------------|
| `output/view_model/ast_oracle_time.py` | `SIGN_NAMES`, `calendar_day_containing`, `calendar_solar_year_index_at`, `CalendarQueryAPI` | `resolve_ast_oracle_calendar()` for Observatory | **Architectural violation** + **Intentional crossover** (Phase 17H/18A.1 presentation) |

**Chain:**
```
/cosmology/live → build_astronomy_platform → resolve_ast_oracle_calendar
  → CalendarQueryAPI().cache → indexer lookups
```

**Conflicts with:** `pipeline.architecture.no_crossover: true` and `COSMOLOGY/output/__init__.py` "Independent of CALENDAR".

### 6.3 Summary diagram

```mermaid
flowchart TB
  subgraph COSMOLOGY["COSMOLOGY"]
    ENG["CosmicEngine / compute_state"]
    TIME["atomic_time"]
    VM["ast_oracle_time.py"]
  end

  subgraph CALENDAR["CALENDAR"]
    RES["EventResolver"]
    API["CalendarQueryAPI"]
    IDX["indexers"]
    ART["artifacts"]
  end

  subgraph ASTROAPP["AstroApp"]
    TS["src/ calendarApi.ts"]
    UI["calendar_ui_v1/"]
  end

  ENG -->|"Required"| RES
  TIME -->|"Required"| API
  VM -->|"Violation / intentional"| IDX
  VM -->|"lazy"| API

  API -->|"Violation"| UI
  UI -->|"Required"| IDX

  TS -->|"HTTP"| API
```

---

## Section 7 — Packaged Application Readiness

**Target shipped app:** Cosmology Engine + Observatory UI + **Calendar Artifact** + Calendar UI — **without** calendar build system, event graph generation, indexers, or projection builders at runtime.

### 7.1 Runtime path analysis

| Runtime path | Works if build internals removed? | Why |
|--------------|-----------------------------------|-----|
| **Expo Calendar tab render** | **YES** | Pure JSON consumer; needs HTTP API returning panel dicts |
| **`GET /calendar/month` (artifact mode, current)** | **NO** | `load_calendar_artifact` still calls `load_cache_from_graphs` → indexers |
| **`GET /calendar/month` (live mode)** | **NO** | Full SWAS + `calendar_ui_v1` + indexers |
| **`GET /calendar/now`** | **NO** | `calendar_snapshot` needs registries from indexer pipeline |
| **`GET /calendar/registry`** | **NO** | Reads `dynamic_registry` + `calendar_registry` from cache |
| **`GET /calendar/navigate/*`** | **PARTIAL** | Panel lookup OK in artifact mode; navigation helpers need registry |
| **`GET /calendar/snapshot`** | **NO** | `graph_lookup_snapshot` over indexed registries |
| **`now_mayan_atomic_s()`** | **YES** | Only needs COSMOLOGY `atomic_time` (engine stays in package) |
| **Observatory AST calendar field** | **NO** | `ast_oracle_time` → `CalendarQueryAPI` → indexers |
| **Artifact compile scripts** | **N/A** | Build-time only — excluded from package by design |
| **Event graph generation** | **N/A** | Build-time only |
| **Phase 11 forensic tests** | **NO** | Require full pipeline + renderer |

### 7.2 What artifact mode actually skips today

| Skipped at request time | Still required at load/request time |
|-------------------------|-------------------------------------|
| `build_compiled_cache` / SWAS execution | `DynamicCycleIndexer.index` |
| `render_month_panel` / `build_month_projection` | `CalendarIndexer.index` |
| Per-request panel JSON build | EVENT_GRAPHS on disk |
| | `enrich_month_panel` (registry lookups) |
| | `graph_lookup_snapshot` for snapshots |

### 7.3 Minimum data for packaged calendar

To serve current UI without indexers, a package would need **precomputed**:

1. All `month_panels/*.json` (already in artifact)
2. `registry_summary` payload (or equivalent frozen JSON)
3. Temporal lookup tables for `calendar_snapshot` / `zodiac_window_index_at` / `calendar_solar_year_index_at` (not fully frozen today)
4. Optional: enriched fields currently added by `panel_enrichment.py` and `phase_event_enrichment.py`

---

## Section 8 — Refactor Targets

### 8.1 SAFE (low coupling, clear ownership)

| Area | Coupling | Notes |
|------|----------|-------|
| `AstroApp/src/lib/calendarApi.ts` | HTTP-only | Already correct packaged boundary |
| `AstroApp/src/components/Calendar*.tsx` | JSON render | No CALENDAR imports |
| `CALENDAR/config/SETTINGS` | Mode flag | Easy to default packaged builds to `artifact` |
| `CALENDAR/models/artifacts/registry.json` | Pointer to current bundle | Data-only |
| `CALENDAR/events/graphs/*.json` | Immutable inputs | Ship as data in dev; omit in packaged if panels + registry frozen |
| `CALENDAR/validation/*` | CI only | Exclude from package |

### 8.2 MEDIUM RISK

| Area | Coupling | Risk |
|------|----------|------|
| `load_calendar_artifact()` rebuilds indexers | Artifact load ≠ pure panel read | Packaged mode still pulls indexer stack |
| `enrich_month_panel` / `phase_event_enrichment` | API layer mutates renderer output | Must be frozen in artifact or replicated in thin reader |
| `registry_summary()` shape | Year/month selectors depend on it | Contract must be frozen in artifact manifest |
| `CALENDAR_UI_GRID_ADAPTER` | Shared between renderer and tests | Move with renderer package |
| `calendarPresentation.ts` AST date from panel | Client derives date from cells vs server `ast_oracle_calendar` | Parallel paths (documented in 18A.2); not blocking separation |
| `provider/factory.py` mode switch | Single factory for dev vs prod | Needs explicit packaged provider implementation |

### 8.3 HIGH RISK

| Area | Coupling | Risk |
|------|----------|------|
| `CALENDAR/api/month_panel.py` → `AstroApp.calendar_ui_v1` | Engine imports UI | Blocks clean CALENDAR package; inversion |
| `AstroApp/calendar_ui_v1` → `CALENDAR.projection` | UI imports engine internals | Bidirectional cycle |
| `MemoryCacheBackend.get_month_panel` | Live SWAS on every process | Dev-only path; must not ship |
| `compile_calendar_artifact` sharing `build_month_panel` | Build = runtime render | Same coupling propagates to artifacts |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | Observatory depends on CALENDAR indexers | Independent of Calendar tab but blocks "no CALENDAR in cosmology package" |
| `calendar_snapshot` / `resolve_now` | Temporal queries need live registries | Packaged app needs frozen temporal index or simplified NOW |
| Event graph generation + `EventResolver` | Entire build system | Must remain dev-only; large surface area |

### 8.4 Ownership boundaries (current vs ideal)

| Concern | Current owner | Packaged ideal owner |
|---------|---------------|----------------------|
| Month panel JSON | `models/artifacts` | Shipped artifact bundle |
| 9-column layout | `AstroApp/calendar_ui_v1` | Renderer lib **or** pre-baked JSON only |
| SWAS / projection | `swas_reconciler` + `projection` | Build-time only |
| Indexers | `indexer/*` | Build-time only |
| Temporal "now" | `CalendarQueryAPI` + COSMOLOGY time | Engine time + frozen lookup table |
| Registry metadata | Built from indexers | Frozen `registry.json` in artifact |
| HTTP API | `api/server.py` | Thin read-only calendar endpoints |

---

## Section 9 — Executive Summary

### Q1: Does the current Calendar UI depend on CALENDAR build internals at runtime?

**Yes — indirectly but materially.**

The Expo Calendar UI only speaks HTTP, but the server **default path is `live` mode**, which:

1. Loads EVENT_GRAPHS from disk
2. Runs `DynamicCycleIndexer` + `CalendarIndexer` on first request
3. Compiles SWAS on first month panel request
4. Invokes `AstroApp.calendar_ui_v1` to render each panel

Even in **`artifact` mode**, `load_calendar_artifact()` still executes `CalendarLiveEngine.load_cache_from_graphs()` (indexers, no SWAS). The React UI therefore depends on a server that **always** embeds the indexer stack today.

### Q2: Can the Calendar UI operate purely from artifacts today?

**Partially — not without further work.**

Setting `ORACLE_CALENDAR_MODE=artifact` (or `SETTINGS.mode="artifact"`) makes **month panel JSON** an O(1) disk lookup. However:

- `/calendar/registry` and `/calendar/now` snapshot logic still require registries built from EVENT_GRAPHS
- Artifact load does not eliminate indexers
- Panel enrichment may still run registry lookups depending on code path
- Client AST header uses panel cell data + local clock (separate from artifact month panels for date component)

**Verdict:** Artifacts cover **panel layout**; they do **not** fully replace the runtime calendar engine for all endpoints the tab uses.

### Q3: Which exact modules would prevent packaging if build internals were removed?

| Module / path | Reason |
|---------------|--------|
| `CALENDAR/models/calendar_live/builder.py` | Orchestrates full pipeline; loaded even in artifact mode |
| `CALENDAR/indexer/dynamic/*` | Required by `load_cache_from_graphs` |
| `CALENDAR/indexer/calendar/*` | Required by `load_cache_from_graphs` |
| `CALENDAR/swas_reconciler/*` | Required in live mode; compile-time in artifact build |
| `CALENDAR/projection/*` | Required by `calendar_ui_v1` and live path |
| `CALENDAR/api/month_panel.py` | Gates renderer + enrichment |
| `AstroApp/calendar_ui_v1/*` | Live panel generation |
| `CALENDAR/events/resolver/*` | Event graph generation (dev builds) |
| `CALENDAR/events/graphs/generator.py` | Offline graph population |
| `CALENDAR/models/artifacts/compile.py` | `compile_calendar_artifact` (dev) |
| `CALENDAR/state/compiled_cache.py` | SWAS memoization (live) |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | Observatory crossover (if cosmology ships without calendar engine) |

### Q4: Which dependencies are intentional and should remain?

| Dependency | Rationale |
|------------|-----------|
| CALENDAR → COSMOLOGY `atomic_time` | Shared Mayan atomic axis for "now" |
| CALENDAR → COSMOLOGY `CosmicState` / `compute_state` | Event graph generation (dev) and resolver |
| CALENDAR → COSMOLOGY `utils.math` | Pure geometry helpers |
| AstroApp TS → HTTP `/calendar/*` | Correct UI boundary |
| Frozen EVENT_GRAPHS (dev) | Immutable boundary ledger |
| Frozen artifact bundles (prod) | Precomputed month panels |
| `ast_oracle_time` → CALENDAR (Observatory) | **Intentional** presentation crossover (documented); separate from Calendar tab but couples packages |

### Q5: Minimum architectural change for Developer vs Packaged modes

**Developer Mode (target: unchanged behavior):**
```
COSMOLOGY → EVENT_GRAPHS → indexers → SWAS → calendar_ui_v1 → enrich → HTTP → UI
```
Keep: `MemoryCacheBackend`, `CalendarLiveEngine`, full `build_month_panel` chain, graph generation scripts.

**Packaged Mode (target: same user-visible output):**
```
ARTIFACT (panels + frozen registry + temporal index) → thin read API → HTTP → UI
```

**Minimum changes (identification only — not proposals):**

1. **New artifact contents:** freeze `registry_summary` and temporal lookup data currently computed from registries at runtime
2. **New load path:** `load_calendar_artifact` (or successor) must **not** call `load_cache_from_graphs` / indexers — only load JSON bundles
3. **Thin provider:** `ArtifactDiskBackend.get_month_panel` already O(1); extend to serve registry + snapshot from frozen data
4. **Decouple renderer:** move `calendar_ui_v1` out of `CALENDAR/api/month_panel.py` build path; renderer becomes build-time-only tool
5. **API server:** packaged binary ships `CalendarQueryAPI` in artifact-only configuration without indexer imports on code path (or separate slim module)
6. **Observatory crossover:** `ast_oracle_time` either ships frozen AST date in cosmology payload from precomputed table, or packaged app includes minimal calendar lookup library — **separate decision** from Calendar tab

**Behavior preservation constraint:** Phase 14 artifact certification (`live` vs `artifact` equivalence) must continue to pass after separation.

---

## Appendix A — Key file index

| Concern | Path |
|---------|------|
| API facade | `CALENDAR/api/CalendarQueryAPI.py` |
| Month panel gate | `CALENDAR/api/month_panel.py` |
| Provider factory | `CALENDAR/provider/factory.py` |
| Live provider | `CALENDAR/provider/memory_cache.py` |
| Artifact provider | `CALENDAR/provider/artifact_disk.py` |
| Live engine | `CALENDAR/models/calendar_live/builder.py` |
| Artifact compile/load | `CALENDAR/models/artifacts/compile.py` |
| Settings | `CALENDAR/config/calendar_settings.py` |
| HTTP routes | `api/server.py` |
| Expo calendar screen | `AstroApp/src/app/calendar.tsx` |
| HTTP client | `AstroApp/src/lib/calendarApi.ts` |
| Python renderer | `AstroApp/calendar_ui_v1/renderer.py` |
| Build script | `scripts/build_calendar_artifact.py` |
| COSMOLOGY crossover | `COSMOLOGY/output/view_model/ast_oracle_time.py` |

## Appendix B — Current version pins

| Registry | Current value |
|----------|---------------|
| Event graph | `event_graph_v1-1` |
| Calendar artifact | `calendar_v1-1-12` (444 month panels) |
| Default mode | `live` (`SETTINGS.mode`) |
| Calendar spec (manifest) | `calendar_v1-0-1` |

---

*End of Phase 18D.A — read-only calendar architecture audit. No repository code modified.*
