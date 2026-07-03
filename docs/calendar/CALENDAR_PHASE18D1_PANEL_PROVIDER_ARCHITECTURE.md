# Phase 18D.1 — Panel Provider Architecture

**Date:** 2026-06-01  
**Phase tag:** 18D.1  
**Status:** Implemented — extraction only; no behavior change

---

## Purpose

Phase 18D.A identified that calendar runtime mixes live pipeline generation, artifact reads, and panel rendering. Phase 18D.1 introduces an explicit **PanelProvider** layer so `CalendarQueryAPI` no longer reasons directly about live vs artifact backends for panel-facing operations.

**Constraints honored:** No API contract changes, no artifact format changes, no indexer removal, no React changes, no Cosmology changes.

---

## Current Architecture

```
Truth (EVENT_GRAPHS → indexers → CalendarRegistry)
  ↓
Projection (SWAS, panel_projection, month_projection)
  ↓
Panel Renderer (AstroApp/calendar_ui_v1 — canonical server-side renderer)
  ↓
Panel JSON (month_panel dict)
  ↓
UI (Expo Calendar tab via HTTP)
```

---

## Developer Runtime (live mode — default)

```
CalendarQueryAPI
  ↓
LivePanelProvider
  ↓
MemoryCacheBackend
  ↓
CalendarLiveEngine.load_cache_from_graphs()
  ↓
get_compiled_cache() → SWAS (lazy)
  ↓
build_month_panel() → render_month_panel() [calendar_ui_v1]
  ↓
enrich_month_panel()
  ↓
Panel JSON
```

---

## Artifact Runtime (artifact mode)

```
CalendarQueryAPI
  ↓
ArtifactPanelProvider
  ↓
ArtifactDiskBackend
  ↓
load_calendar_artifact()
  ↓
month_panels/{NNNN}.json  (O(1) lookup)
  ↓
Panel JSON
```

Note: `load_calendar_artifact()` still runs indexers from EVENT_GRAPHS at init — unchanged in 18D.1.

---

## Provider Hierarchy

| Type | Module | Delegates to |
|------|--------|--------------|
| `PanelProvider` (ABC) | `CALENDAR/provider/panels/base.py` | Shared: snapshot, registry, navigation, resolve_now |
| `LivePanelProvider` | `CALENDAR/provider/panels/live_provider.py` | `MemoryCacheBackend` |
| `ArtifactPanelProvider` | `CALENDAR/provider/panels/artifact_provider.py` | `ArtifactDiskBackend` |
| `DelegatingPanelProvider` | `CALENDAR/provider/panels/factory.py` | Generic `CalendarProvider` wrap |

**Factories:**

- `create_panel_provider(mode=...)` — mirrors `create_calendar_provider` mode resolution
- `wrap_calendar_provider(provider)` — wraps existing `CalendarProvider` for backward compatibility

---

## CalendarQueryAPI Changes

`CalendarQueryAPI` now holds `_panel_provider: PanelProvider` and delegates:

| Method | Delegation |
|--------|------------|
| `month_panel` | `panel_provider.get_month_panel` |
| `registry_summary` | `panel_provider.registry_summary` |
| `resolve_now` | `panel_provider.resolve_now` |
| `navigate_month` / `navigate_year` | `panel_provider.navigate_*` |
| `calendar_snapshot` | `panel_provider.calendar_snapshot` |
| `month_panel_at` | `panel_provider.month_panel_at` |
| `cache`, `registry`, `mode` | `panel_provider.*` |

**Backward compatibility:**

- `api.provider` still returns underlying `CalendarProvider` (`panel_provider.backend`)
- `CalendarQueryAPI(provider=...)` still accepted via `wrap_calendar_provider`
- New optional `panel_provider=` constructor argument

---

## Panel Renderer Ownership (documentation only)

`AstroApp/calendar_ui_v1/` is **not** React UI. It is the **canonical panel renderer**:

- Consumes projection outputs (`build_month_projection`, SWAS models)
- Produces panel JSON dicts
- Used by live generation and artifact compilation

**Intended future location (NOT MOVED in 18D.1):**

```
CALENDAR/panel_renderer/
  or
CALENDAR/rendering/panel_renderer/
```

---

## Future Architecture Goals (NOT IMPLEMENTED)

| Goal | Status |
|------|--------|
| Artifact-only packaged mode | Not implemented |
| Build-time renderer only | Not implemented |
| Runtime artifact reader without indexers | Not implemented |
| Move `calendar_ui_v1` into `CALENDAR/` | Documented only |
| Decouple `CALENDAR/api/month_panel.py` from AstroApp import | Future 18D.2+ |
| Freeze registry + temporal lookups in artifact | Future |

---

## Files Added

```
CALENDAR/provider/panels/__init__.py
CALENDAR/provider/panels/base.py
CALENDAR/provider/panels/live_provider.py
CALENDAR/provider/panels/artifact_provider.py
CALENDAR/provider/panels/factory.py
docs/CALENDAR_PHASE18D1_PANEL_PROVIDER_ARCHITECTURE.md
```

## Files Modified

```
CALENDAR/api/CalendarQueryAPI.py
CALENDAR/provider/__init__.py
AstroApp/calendar_ui_v1/__init__.py
AstroApp/calendar_ui_v1/renderer.py
```

---

## Blockers for 18D.2

1. **`CALENDAR/api/month_panel.py` → `AstroApp.calendar_ui_v1`** — engine still imports renderer; move deferred
2. **Artifact load still runs indexers** — `load_calendar_artifact` unchanged; packaged mode needs new load path
3. **`create_calendar_provider` vs `create_panel_provider`** — both coexist; eventual consolidation possible
4. **Phase 14 equivalence** — must continue to pass after any renderer relocation

---

*End of Phase 18D.1 panel provider architecture.*
