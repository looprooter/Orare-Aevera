# Phase 18D.5B — Calendar Service Consolidation

**Date:** 2026-06-01  
**Phase tag:** 18D.5B  
**Status:** Implemented

---

## Objective

Eliminate duplicate `CalendarQueryAPI` singleton ownership and establish one process-wide calendar service. Architectural only — no behavior, artifact format, HTTP contract, or Cosmology output changes.

Prior audit context: [`CALENDAR_PHASE18D5A_ARTIFACT_COMPLETENESS_AUDIT.md`](CALENDAR_PHASE18D5A_ARTIFACT_COMPLETENESS_AUDIT.md)

---

## Previous Ownership Model

Two independent runtime singletons could construct separate `CalendarQueryAPI` instances:

```
Calendar Tab (HTTP)
  → api/server.py
  → _calendar_api = CalendarQueryAPI()     ← owner A

Observatory AST
  → COSMOLOGY/output/view_model/ast_oracle_time.py
  → @lru_cache _calendar_api()             ← owner B
  → CalendarQueryAPI()
```

Each owner resolved mode independently via `CalendarQueryAPI.__init__` → `resolve_calendar_mode()`. Both could pin mode at different times and load separate provider instances. This was architectural duplication, not a known correctness bug.

---

## New Ownership Model

```
Calendar Tab (HTTP)                    Observatory AST
        ↓                                      ↓
   api/server.py              ast_oracle_time.py
        ↓                                      ↓
        └──────────► CALENDAR.runtime ◄────────┘
                         get_calendar_api()
                                ↓
                      CalendarQueryAPI (once)
                                ↓
                         PanelProvider
                    LivePanelProvider | ArtifactPanelProvider
```

**Single runtime owner:** `CALENDAR/runtime/calendar_service.py`

---

## Runtime Architecture

```mermaid
flowchart TB
    HTTP["api/server.py<br/>/calendar/* routes"]
    AST["COSMOLOGY ast_oracle_time.py<br/>resolve_ast_oracle_calendar"]
    SVC["CALENDAR.runtime.calendar_service<br/>get_calendar_api()"]
    API["CalendarQueryAPI<br/>(process singleton)"]
    PP["PanelProvider"]
    LIVE["LivePanelProvider"]
    ART["ArtifactPanelProvider"]

    HTTP --> SVC
    AST --> SVC
    SVC --> API
    API --> PP
    PP --> LIVE
    PP --> ART
```

---

## Singleton Lifecycle

| Stage | Behavior |
|-------|----------|
| First call | `get_calendar_api()` acquires lock, constructs `CalendarQueryAPI()` once |
| Subsequent calls | Returns cached instance (fast path without lock after init) |
| Mode resolution | Unchanged — delegated to `CalendarQueryAPI.__init__` → `resolve_calendar_mode()` |
| Provider selection | Unchanged — `create_calendar_provider()` inside API init |
| Tests | `reset_calendar_api()` clears instance under lock; not used in production |

Thread safety: double-checked locking with `threading.Lock()` — sufficient for current FastAPI + COSMOLOGY usage.

---

## Public API

```python
from CALENDAR.runtime import get_calendar_api, reset_calendar_api

api = get_calendar_api()       # shared instance
reset_calendar_api()           # tests / dev only
```

Exported from `CALENDAR/runtime/__init__.py`.

---

## Service Responsibilities

- Lazily construct `CalendarQueryAPI` exactly once per process
- Reuse the same instance for HTTP routes and COSMOLOGY AST resolution
- Preserve existing mode resolution (`ORACLE_CALENDAR_MODE`, `SETTINGS.mode`)
- Preserve provider selection (live vs artifact)
- Preserve artifact/live panel and AST behavior via unchanged `PanelProvider` layer
- Expose `reset_calendar_api()` for test isolation only

---

## Files Added

| Path | Purpose |
|------|---------|
| `CALENDAR/runtime/__init__.py` | Package exports |
| `CALENDAR/runtime/calendar_service.py` | Singleton owner |
| `tests/test_calendar_phase18d5b_calendar_service.py` | Consolidation acceptance tests |
| `docs/CALENDAR_PHASE18D5B_CALENDAR_SERVICE_CONSOLIDATION.md` | This document |

---

## Files Modified

| Path | Change |
|------|--------|
| `api/server.py` | Removed `_calendar_api`; routes call `get_calendar_api()` |
| `COSMOLOGY/output/view_model/ast_oracle_time.py` | Removed `@lru_cache` local singleton; uses `get_calendar_api()` |

---

## Repository Audit — `CalendarQueryAPI()` Instantiations

| Location | Classification | Action |
|----------|----------------|--------|
| `api/server.py` | Runtime owner | **Consolidated** → `get_calendar_api()` |
| `COSMOLOGY/.../ast_oracle_time.py` | Runtime owner | **Consolidated** → `get_calendar_api()` |
| `tests/test_calendar_*.py` (30+ files) | Tests | **Kept** — explicit `mode=` / `provider=` fixtures |
| `scripts/run_phase11_*_audit.py` | Tooling | **Kept** — standalone audit scripts |
| `scripts/diag_swas_v2.py`, `swas_histogram.py` | Diagnostics | **Kept** — CLI diagnostics |
| `AstroApp/calendar_ui_v1_diagnostics/` | Diagnostics | **Kept** — snapshot/diff tooling |

**Result:** Exactly one runtime owner (`CALENDAR.runtime.calendar_service`). No other production code constructs `CalendarQueryAPI()` at module import or route level.

---

## Acceptance Criteria

| Criterion | Status |
|-----------|--------|
| A. Exactly one runtime owner | ✓ `CALENDAR.runtime.calendar_service` |
| B. Calendar HTTP routes identical | ✓ Same API methods, same singleton |
| C. Observatory AST identical | ✓ Same `ast_calendar_at` path |
| D. Artifact mode frozen bundles only | ✓ Unchanged (18D.3) |
| E. Live mode identical | ✓ Unchanged provider path |
| F. 18D.3 purity guarantees | ✓ No provider/loader changes |
| G. HTTP routes do not create new instances | ✓ Patched-init test |
| H. AST path does not create new instances | ✓ Shared singleton test |
| I. API contracts unchanged | ✓ No route signature changes |
| J. JSON outputs unchanged | ✓ No logic changes |

---

## Remaining Known Gaps

1. **Import graph** — live modules still importable in artifact mode (18D.5A; packaging phase).
2. **Default mode** — `SETTINGS.mode="live"` unless env overrides (unchanged).
3. **Test fixtures** — tests still construct isolated `CalendarQueryAPI(mode=...)` instances by design.
4. **Diagnostics scripts** — own instances for offline analysis (justified).
5. **No startup mode pinning** — mode resolved on first `get_calendar_api()` call (same as before for server; AST previously lazy on first resolve).

---

## Explicit Non-Goals (unchanged)

- Live pipeline removal, indexer removal, SWAS removal
- Artifact format / compile pipeline changes
- React UI, PanelProvider logic, Cosmology calculations
- Certification expansion

---

## Related Phases

- [18D.1 Panel Provider](CALENDAR_PHASE18D1_PANEL_PROVIDER_ARCHITECTURE.md)
- [18D.3 Artifact Purity](CALENDAR_PHASE18D3_ARTIFACT_PURITY.md)
- [18D.4 AST Boundary](CALENDAR_PHASE18D4_AST_BOUNDARY_ISOLATION.md)
- [18D.5A Completeness Audit](CALENDAR_PHASE18D5A_ARTIFACT_COMPLETENESS_AUDIT.md)
