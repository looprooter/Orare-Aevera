# Orae Aevara — Repository Structure

**Phase:** 21.2 (repository stabilization)  
**Product version:** v1.0.1  
**Last updated:** 2026-06-01

This document describes the **current** top-level layout after Phase 21.2. For the relocation log and before/after comparison, see [`ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md`](ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md).

---

## Top-level directories

| Directory | Purpose |
|-----------|---------|
| **`api/`** | FastAPI application (`server.py`), static UI mount (`static_ui.py`). Serves calendar, cosmology, and exported Expo web UI. |
| **`AstroApp/`** | Expo / React source for Observatory and Calendar UI. Built to `frontend/dist/`; not required at end-user runtime after static export. |
| **`CALENDAR/`** | Calendar engine, artifact loader, panel renderer, validation, and certification. Active artifact: `models/artifacts/calendar_v1-1-1/`. |
| **`CALENDAR_UI_GRID_ADAPTER/`** | Shared 9-column grid contract used by the panel renderer (runtime-required). |
| **`COSMOLOGY/`** | Astronomical engine, ephemeris, observatory cross-checks, and live API serialization. |
| **`DATA/`** | Reference ephemeris, Horizons snapshots, validation manifests, and path helpers (`paths.py`). |
| **`DIVINATION/`** | Placeholder / future divination module (not on v1.0.1 runtime path). |
| **`docs/`** | Architecture, phase reports, packaging, and repository documentation. |
| **`embedded_python/`** | Locally built Windows embedded Python 3.10 tree (generated; gitignored). |
| **`frontend/`** | Static web export output (`dist/`) consumed by the API static mount. |
| **`legacy/`** | Archived phase docs, historical artifacts, scratch logs, superseded packaging sources, and AstroApp experiments. **Not runtime.** |
| **`packaging/`** | Release metadata (`runtime_manifest.json`), build wrapper scripts (`build/`), Windows installer (Inno Setup), icons, and C# launcher sources. |
| **`scripts/`** | Launcher, embedded/package/release builders, verification, and maintenance tooling. |
| **`tests/`** | Pytest suite for calendar, cosmology, launcher, packaging, and architecture guards. |
| **`dist/`** | Generated portable staging and release bundles (gitignored except when present locally). |

---

## Top-level files (intentional entry points)

| File | Purpose |
|------|---------|
| **`start_orae_aevara.bat` / `.sh`** | Primary user entry — starts embedded or dev runtime. |
| **`stop_orae_aevara.bat` / `.sh`** | Stops launcher-managed API process. |
| **`README.md`** | Project overview. |
| **`README_FIRST_RUN.md`** | Operator guide for dev and release builds. |
| **`pyproject.toml` / `poetry.lock`** | Developer dependency lock (not shipped to end users). |
| **`LICENSE`** | Source-available, all-rights-reserved terms (authoritative). |
| **`LICENSE.txt`** | Distribution copy for installer and release bundle. |
| **`.gitignore`** | Ignores embedded runtime, `dist/`, embed zip downloads, and root scratch patterns. |

Build wrappers were consolidated under **`packaging/build/`** (see stabilization doc). Root wrappers were removed to keep the repository root clean; documentation references the new paths.

---

## Key sub-structures

### `packaging/`

```
packaging/
├── build/                    # Thin wrappers → scripts/*.py (cd to repo root)
├── runtime_manifest.json     # Machine-readable packaging inventory (v1.0.1)
└── windows/                  # Inno Setup, ICO, OraeAevaraLauncher.cs
```

### `legacy/`

```
legacy/
├── artifacts/                # calendar_v1-1-12, calendar_v1-1-12_refresh
├── astroapp/                 # calendar_ui_v1, calendar_ui_v1_diagnostics
├── archive/packaging/        # Superseded orae_aevara.c
├── examples/                 # main.py (cosmology demo)
├── scratch/                  # Relocated root logs and diagnostic output
├── docs/, data/, ui/         # Phase 18B archives (unchanged in 21.2)
└── README.md
```

### `CALENDAR/models/artifacts/`

Only the **certified** artifact ships and is registered:

- **Active:** `calendar_v1-1-1/` (registry `current`)
- **Historical:** moved to `legacy/artifacts/` in 21.2

### `dist/` (generated)

| Path | Purpose |
|------|---------|
| `OraeAevara_staging/` | Portable package assembly tree |
| `OraeAevara_v1.0.1/` | Release bundle (ZIP, SHA256SUMS, notes) |

Stale trees `OraeAevara/` and `OraeAevara_v101/` were removed in 21.2.

---

## What is *not* at repository root anymore

Phase 21.1 identified these as relocation candidates; Phase 21.2 moved them:

- `main.py` → `legacy/examples/main.py`
- `runtime_manifest.json` → `packaging/runtime_manifest.json`
- `build_*.bat` / `build_static_frontend.sh` → `packaging/build/`
- Root logs and scratch → `legacy/scratch/`
- Historical calendar bundles → `legacy/artifacts/`
- AstroApp experiments → `legacy/astroapp/`
- Superseded `orae_aevara.c` → `legacy/archive/packaging/windows/`

---

## Nested Git

`AstroApp/.git` was an **accidental nested repository** (no separate remote history of product value). Metadata was removed in 21.2; `AstroApp/` is now part of the primary working tree. See stabilization doc for details.

---

## Related documents

- [`ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md`](ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md) — relocations, verification, before/after trees
- [`ORAE_AEVARA_REPOSITORY_AUDIT.md`](ORAE_AEVARA_REPOSITORY_AUDIT.md) — Phase 21.1 inventory (pre-21.2 snapshot)
- [`ORAE_AEVARA_BUILD_PIPELINE.md`](ORAE_AEVARA_BUILD_PIPELINE.md) — build order
- [`README_FIRST_RUN.md`](../README_FIRST_RUN.md) — operator instructions
