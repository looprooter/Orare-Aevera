# Orae Aevara — Runtime Dependencies (Phase 20.4 / 20.5)

**Date:** 2026-06-25 (updated Phase 20.5)  
**Phase tag:** 20.5 — static frontend at runtime  
**Audit type:** Read-only classification (20.4) + packaging update (20.5)  
**Certified release:** `calendar_v1-1-1` · mode `artifact`  
**Machine-readable manifest:** [`packaging/runtime_manifest.json`](../packaging/runtime_manifest.json)

> **Phase 20.5:** End-user runtime no longer requires Node.js or Expo. The UI is served from `frontend/dist/` by FastAPI. Node remains a **developer** dependency for rebuilding the static export only. See [ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md](ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md).

---

## Purpose

Identify exactly what is required for an end user to run Orae Aevara **after certification**, separate from build-time, development, and certification infrastructure.

---

## Executive summary

| Category | Approx. share of repo | Required to run app? |
|----------|----------------------|----------------------|
| **Runtime** | ~40% (code + artifact + ELP data + AstroApp) | **Yes** |
| **Build-time** | ~5% (artifact compile, icon gen) | No (pre-shipped artifact) |
| **Development** | ~35% (tests, scripts, diagnostics, legacy) | No |
| **Certification** | ~10% (validation suites, phase tests) | No |
| **Documentation** | ~10% | User guide only |

**Current delivery model:** Client (Expo) + server (FastAPI) + frozen calendar artifact + ELP reference data.

---

## Top-level component classification

| Path | Classification | Runtime required? | Notes |
|------|----------------|-------------------|-------|
| `api/` | **Runtime** | Yes | HTTP entrypoint (`api.server:app`) |
| `COSMOLOGY/` | **Runtime** | Yes | Live engine for Observatory (`/cosmology/live`) |
| `CALENDAR/` | **Runtime** | Yes | Artifact loader, runtime service, panel renderer (import graph includes live modules) |
| `DATA/reference/elp82b/` | **Runtime** | Yes | ELP1–ELP36 lunar coefficients |
| `DATA/` (other) | **Runtime optional** | No* | Horizons/validation JSON for audit/diagnostic API routes |
| `AstroApp/` | **Build-time (UI source)** | No | Expo source; rebuild via `build_static_frontend.py` |
| `frontend/dist/` | **Runtime** | Yes | Production static web export (Phase 20.5) |
| `start_orae_aevara.*` | **Runtime** | Yes | Product launcher entrypoints |
| `stop_orae_aevara.*` | **Runtime** | Yes | Product shutdown entrypoints |
| `scripts/orae_aevara_launcher.py` | **Runtime** | Yes | Launcher orchestrator |
| `README_FIRST_RUN.md` | **Documentation** | Recommended | End-user guide |
| `runtime_manifest.json` | **Documentation** | Recommended | Packaging manifest (`packaging/runtime_manifest.json`) |
| `pyproject.toml` / `poetry.lock` | **Build-time** | Yes† | Required for current Poetry install workflow |
| `.venv/` | **Development** | Yes† | Created by `poetry install` |
| `CALENDAR/models/artifacts/calendar_v1-1-1/` | **Runtime** | Yes | Certified frozen bundle |
| `legacy/artifacts/calendar_v1-1-12/` | **Development** | No | Historical artifact archived (Phase 21.2) |
| `CALENDAR/models/artifacts/registry.json` | **Runtime** | Yes | Active artifact pointer |
| `scripts/` (except launcher) | **Build-time / Development** | No | Artifact build, audits, data fetch |
| `tests/` | **Certification** | No | Regression and certification gates |
| `docs/` | **Documentation** | No | Architecture and phase reports |
| `legacy/` | **Development** | No | Archived UI and phase docs |
| `DIVINATION/` | **Development** | No | Skeleton subsystem; not used by current UI/API |
| `CALENDAR_UI_GRID_ADAPTER/` | **Development** | No | Legacy adapter; not on UI hot path |
| `AstroApp/calendar_ui_v1_diagnostics/` | **Development** | No | Pipeline diff tooling |
| `.orae_aevara/` | **Runtime state** | Created at launch | PID file |
| `.pytest_cache/` | **Development** | No | Test cache |
| `legacy/examples/main.py` | **Development** | No | Legacy cosmology demo (archived Phase 21.2) |
| `*.log`, `diag.txt`, etc. | **Development** | No | Local developer artifacts |

\*Not required for Calendar tab or primary Observatory live view.  
†Required today because distribution uses Poetry + npm; future packages will embed frozen venv / static web build.

---

## Runtime payload — detailed

### 1. Python backend

**Entry:** `api/server.py` → `uvicorn api.server:app`

**Source packages (imported at runtime):**

| Package | Role |
|---------|------|
| `api/` | HTTP routes |
| `COSMOLOGY/` | CosmicEngine, live output pipeline, metadata |
| `CALENDAR/` | CalendarQueryAPI, artifact loader, runtime service |
| `DATA/` | Path helpers; `reference/elp82b` read by ephemeris |

**Declared API dependencies** (`poetry install --with api`):

- `fastapi` 0.136.3
- `uvicorn[standard]` 0.48.0
- Transitive: `starlette`, `pydantic`, `anyio`, `httptools`, `websockets`, etc. (see `runtime_manifest.json`)

**Not imported by primary UI paths:**

- `DIVINATION/` (packaged in pyproject but unused)
- `tests/`
- `CALENDAR/validation/` (certification only unless explicitly invoked)

### 2. Certified calendar artifact

**Active bundle:** `CALENDAR/models/artifacts/calendar_v1-1-1/`

| Asset | Required |
|-------|----------|
| `manifest.json` | Yes |
| `registry.json` | Yes |
| `temporal_index.json` | Yes |
| `swas_snapshot.json` | Yes |
| `index.json` | Yes |
| `month_panels/*.json` (444 files) | Yes |

**Registry:** `CALENDAR/models/artifacts/registry.json` → `"current": "calendar_v1-1-1"`

**Runtime behavior:** JSON load only — no indexers, SWAS, or projection at request time (Phase 18D.3).

### 3. Configuration

| File | Purpose |
|------|---------|
| `CALENDAR/config/calendar_settings.py` | `SETTINGS.mode=artifact`, lineage `calendar_v1-1-1` |
| `CALENDAR/models/artifacts/registry.json` | Artifact pointer |
| `CALENDAR/events/graphs/registry.json` | Lineage metadata (`event_graph_v1-1`) |
| `ORACLE_CALENDAR_MODE=artifact` | Set by launcher (authoritative when present) |

### 4. Reference data (Observatory)

| Path | Required | Purpose |
|------|----------|---------|
| `DATA/reference/elp82b/ELP1`–`ELP36` | **Yes** | Lunar ephemeris series |
| `DATA/reference/elp82b/README` | Recommended | Provenance |
| `DATA/horizons/` | No | Validation/audit API routes |
| `DATA/validation/` | No | Validation snapshots |

VSOP87 planetary ephemeris: coefficients embedded in `COSMOLOGY` (no external DATA files).

Leap-second table: embedded in `COSMOLOGY/time/leap_seconds.py`.

### 5. Expo frontend

**Root:** `AstroApp/`

| Required | Path |
|----------|------|
| Source | `AstroApp/src/` |
| Config | `app.json`, `app.config.js`, `package.json` |
| Installed deps | `AstroApp/node_modules/` |
| Icons (20.1) | `AstroApp/assets/images/` |
| Optional env | `AstroApp/.env` |

**API consumption:** `src/lib/cosmicApi.ts`, `src/lib/calendarApi.ts` → `EXPO_PUBLIC_COSMIC_API_URL`

### 6. Launcher (Phase 20.3)

| File | Role |
|------|------|
| `start_orae_aevara.bat` / `.sh` | User entry |
| `stop_orae_aevara.bat` / `.sh` | User stop |
| `scripts/orae_aevara_launcher.py` | Validate → API → health poll → Expo |

---

## Build-time only (not required after certification)

| Path / tool | Purpose |
|-------------|---------|
| `scripts/build_calendar_artifact.py` | Compile frozen bundle |
| `scripts/promote_calendar_artifact.py` | Registry pointer update |
| `scripts/refresh_artifact_purity_bundle.py` | Rebuild purity fields |
| `scripts/generate_orae_aevara_icon.py` | Icon asset generation |
| `scripts/generate_event_graphs.py` | Event graph compilation |
| `scripts/fetch_*.py` | External reference data acquisition |
| `scripts/run_phase*_audit.py` | Historical audits |
| `scripts/diag_swas_v2.py`, `swas_histogram.py` | SWAS diagnostics |

---

## Certification only

| Path | Purpose |
|------|---------|
| `tests/` | Full regression + phase certification |
| `CALENDAR/validation/phase14_artifact_certification.py` | Live vs artifact equivalence |
| `CALENDAR/validation/phase11_*` | Distribution and alignment audits |
| `scripts/run_phase4_validation.py` | Validation runner |

End users **do not** run certification to use the product.

---

## Development only

| Path | Purpose |
|------|---------|
| `legacy/` | Archived cosmology tab, old docs |
| `AstroApp/calendar_ui_v1_diagnostics/` | Snapshot/diff tooling |
| `CALENDAR/_archive/` | Archived calendar code |
| `CALENDAR/legacy/` | Legacy calendar modules |
| `CALENDAR_UI_GRID_ADAPTER/` | Grid adapter experiment |
| `AstroApp/assets/expo.icon/` | Legacy iOS icon set |
| `.pytest_cache/`, `.venv/` | Local tool state |
| Root `*.log`, `diag.txt`, `swas_hist.txt` | Developer session files |
| `calendar_v1-1-12/` artifact | Superseded bundle (retained, not active) |

---

## What is NOT required at runtime

Explicit list for packaging minimization:

- Rebuilding `calendar_v1-1-1`
- Running pytest / Phase 14 certification
- Running `load_cache_from_graphs` / indexers / SWAS reconciler
- `scripts/` except `orae_aevara_launcher.py`
- `tests/`
- `docs/` (except user README)
- `legacy/`
- `DIVINATION/`
- `DATA/horizons/`, `DATA/validation/` (primary UI)
- Historical artifact `calendar_v1-1-12/`
- Expo diagnostics under `calendar_ui_v1_diagnostics/`

---

## Import-graph note (known gap)

Artifact mode does **not execute** live calendar pipelines, but Python still **imports** live calendar modules (`CalendarLiveEngine`, indexers, etc.) because they remain in the package tree. This affects disk footprint and future physical packaging (Phase 20.6), not correctness.

---

## Launcher cross-reference

See [Phase 20.4 packaging plan](ORAE_AEVARA_PHASE20_4_PACKAGING_PLAN.md) § Launcher audit.

---

## Related documents

- [`packaging/runtime_manifest.json`](../packaging/runtime_manifest.json)
- [Packaging inventory (20.2)](ORAE_AEVARA_PACKAGING_INVENTORY.md)
- [Build pipeline (20.2)](ORAE_AEVARA_BUILD_PIPELINE.md)
- [First run guide](../README_FIRST_RUN.md)
