# Orae Aevara — Repository Audit (Phase 21.1)

> **Note:** Phase 21.2 executed approved relocations from this audit. Current layout: [`ORAE_AEVARA_REPOSITORY_STRUCTURE.md`](ORAE_AEVARA_REPOSITORY_STRUCTURE.md). Relocation log: [`ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md`](ORAE_AEVARA_PHASE21_2_REPOSITORY_STABILIZATION.md).

**Date:** 2026-06-01  
**Phase:** 21.1 — documentation only  
**Product version audited:** v1.0.1  
**Repository path on disk:** `Oracle_LLM/`  
**Rule:** Nothing moved, renamed, or deleted in this phase.

This document is the authoritative top-level inventory of the Orae Aevara repository in preparation for Phase 21.2 stabilization and public publication.

---

## Executive summary

| Category | Top-level count | Notes |
|----------|-----------------|-------|
| Runtime source trees | 6 | `api`, `CALENDAR`, `COSMOLOGY`, `DATA`, `CALENDAR_UI_GRID_ADAPTER`, `frontend/` |
| Development trees | 4 | `AstroApp`, `scripts`, `tests`, `DIVINATION` |
| Build / packaging | 2 | `packaging`, root `build_*.bat` wrappers |
| Documentation | 1 | `docs/` (36 markdown files) |
| Archive / legacy | 2 | `legacy/`, plus archived subtrees (see §5) |
| Generated / local | 5+ | `dist/`, `embedded_python/`, `.venv/`, `.pytest_cache/`, `.orae_aevara/` |

**Certified release artifact:** `calendar_v1-1-1` (artifact mode)  
**Shipped UI:** `frontend/dist/` (static export from `AstroApp/`)  
**Shipped runtime:** assembled into `dist/OraeAevara_staging/` → installer / portable ZIP

---

## Task 1 — Top-level directory inventory

### Visible directories

| Folder | Classification | Ships in v1.0.1 | Long-term | Purpose | Major dependencies |
|--------|----------------|-----------------|-----------|---------|-------------------|
| `api/` | **Runtime** | ✓ | Yes | FastAPI HTTP entrypoint (`api.server:app`), static UI mount (`static_ui.py`) | `CALENDAR`, `COSMOLOGY`, `DATA` (transitive) |
| `AstroApp/` | **Development** | ✗ (source only) | Yes | Expo/React Native UI source; builds `frontend/dist/` via `expo export` | Node/npm, `api` (HTTP client at runtime) |
| `CALENDAR/` | **Runtime** | ✓ (trimmed) | Yes | Calendar runtime, artifact loader, panel renderer, certification modules | `COSMOLOGY`, `CALENDAR_UI_GRID_ADAPTER` |
| `CALENDAR_UI_GRID_ADAPTER/` | **Runtime** | ✓ | Yes | Grid column labels imported by `CALENDAR.panel_renderer` | None (constants adapter) |
| `COSMOLOGY/` | **Runtime** | ✓ | Yes | Aevaran cosmology engine, Observatory live pipeline, ephemeris backends | `DATA` (reference paths, ELP coefficients) |
| `DATA/` | **Runtime** (partial) | ✓ (minimal) | Yes | Reference data, Horizons vectors, validation snapshots, path registry | None (data root) |
| `DIVINATION/` | **Development** | ✗ | Optional | Skeleton symbolic/meaning layer; not on UI/API hot path | `COSMOLOGY`, `CALENDAR` (future) |
| `docs/` | **Documentation** | Optional | Yes | Architecture, phase reports, packaging, release notes | None |
| `embedded_python/` | **Generated** | ✓ (as `runtime/python/`) | Regenerated | Windows embeddable CPython 3.10 + locked site-packages | Built from `scripts/requirements-embedded.txt` |
| `frontend/` | **Generated** (content) | ✓ (`dist/` only) | Yes | Production static web export container | Built from `AstroApp/` |
| `legacy/` | **Archive** | ✗ | Archive | Phase docs, audit JSON, removed UI, archived Horizons | Referenced via `DATA/paths.py` fallbacks |
| `packaging/` | **Build** | ✗ (inputs only) | Yes | Inno Setup script, Windows launcher source, `.ico` | `dist/OraeAevara_staging/` |
| `scripts/` | **Build + Runtime** | Partial (`launcher/` copy) | Yes | Artifact build, audits, embedded Python, release pipeline, **product launcher** | Entire repo for builders |
| `tests/` | **Certification** | ✗ | Yes | Regression and phase certification suites (82 `test_*.py` files) | All runtime packages |
| `dist/` | **Generated** | ✓ (output) | Regenerated | Staging tree, portable ZIP, release bundle, historical package copies | `scripts/build_orae_aevara_*` |

### Hidden / local directories (repository root)

| Folder | Classification | Ships | Purpose |
|--------|----------------|-------|---------|
| `.orae_aevara/` | **Generated** | ✗ | Launcher PID/runtime state (`runtime.json`) when using dev launcher |
| `.pytest_cache/` | **Generated** | ✗ | Pytest cache |
| `.venv/` | **Generated** | ✗ | Poetry virtual environment (developer machine) |

### Notable nested directories (not top-level)

| Path | Classification | Ships | Notes |
|------|----------------|-------|-------|
| `CALENDAR/models/artifacts/calendar_v1-1-1/` | **Runtime** | ✓ | Certified frozen calendar bundle |
| `CALENDAR/models/artifacts/calendar_v1-1-12/` | **Archive** | ✗ | Historical artifact; excluded from package builder |
| `CALENDAR/models/artifacts/calendar_v1-1-12_refresh/` | **Archive** | ✗ | Transitional artifact workspace |
| `CALENDAR/_archive/` | **Archive** | ✗ | Forensics, deprecated reconcilers, legacy graphs (22 files) |
| `CALENDAR/validation/` | **Certification** | ✗ | In-repo audit runners (excluded from package) |
| `CALENDAR/legacy/` | **Archive** | ✗ | Additional calendar legacy subtree |
| `DATA/reference/elp82b/` | **Runtime** | ✓ | ELP lunar coefficients (ELP1–ELP36) — Observatory requirement |
| `DATA/horizons/` | **Runtime optional** | ✗ | Frozen validation vectors; diagnostic API routes |
| `DATA/validation/` | **Runtime optional** | ✗ | Validation snapshots |
| `AstroApp/node_modules/` | **Generated** | ✗ | ~33k files; npm install output |
| `AstroApp/calendar_ui_v1_diagnostics/` | **Development** | ✗ | UI pipeline diff tooling |
| `AstroApp/calendar_ui_v1/` | **Archive** | ✗ | Empty / placeholder legacy UI folder |
| `AstroApp/.expo/` | **Generated** | ✗ | Expo dev/export cache |
| `AstroApp/.git/` | **Anomaly** | ✗ | Nested git repository inside `AstroApp/` |

### Approximate file counts (including nested content)

| Directory | Files (approx.) | Comment |
|-----------|-----------------|---------|
| `AstroApp/` | 33,867 | Dominated by `node_modules/` (~113 files without) |
| `dist/` | 9,347 | Staging + embedded Python copies |
| `embedded_python/` | 2,774 | Local embedded interpreter build |
| `CALENDAR/` | 1,638 | Includes artifact JSON panels |
| `COSMOLOGY/` | 305 | Engine + observatory |
| `tests/` | 168 | Includes `__pycache__` |
| `legacy/` | 160 | Docs + audit JSON |
| `scripts/` | 54 | Build, audit, launcher |
| `DATA/` | 95 | Reference + horizons + validation |
| `docs/` | 36 | Markdown documentation |
| `frontend/dist/` | ~10 | Static export pages + JS bundle |
| `api/` | 6 | Includes `__pycache__` |
| `packaging/` | 4 | ISS, CS, C, ICO |
| `DIVINATION/` | 10 | Skeleton package |

---

## Task 2 — Root file inventory

Every file directly under the repository root:

| File | Purpose | Class | Generated? | Keep in root? | Phase 21.2 relocation candidate? | Notes |
|------|---------|-------|------------|---------------|----------------------------------|-------|
| `.gitignore` | Git ignore rules for build artifacts | Build | Authored | **Yes** | No | Ignores `embedded_python/`, `dist/`, `python-*.zip` |
| `README.md` | Repository entry / subsystem map | Documentation | Authored | **Yes** | No | Primary developer onboarding |
| `README_FIRST_RUN.md` | End-user first-run guide | Documentation | Authored | **Yes** | Optional → `docs/` | Copied into release package |
| `LICENSE.txt` | Distribution license notice | Documentation | Authored | **Yes** | No | Shipped in release bundle |
| `pyproject.toml` | Poetry project definition | Build | Authored | **Yes** | No | Declares packages: `COSMOLOGY`, `DATA`, `CALENDAR`, `DIVINATION` |
| `poetry.lock` | Locked Python dependencies | Build | Authored | **Yes** | No | API group for FastAPI/uvicorn |
| `runtime_manifest.json` | Machine-readable packaging manifest | Documentation | Authored | **Yes** | Optional → `packaging/` | Version field still `1.0.0` (stale vs v1.0.1) |
| `main.py` | Cosmology_v1 CLI demo | Development | Authored | Optional | **Yes** → `legacy/` or `examples/` | Not used by launcher or API |
| `start_orae_aevara.bat` | Windows dev launcher wrapper | Runtime | Authored | **Yes** | Optional → `packaging/` | Prefers `embedded_python/` when present |
| `start_orae_aevara.sh` | Unix dev launcher wrapper | Runtime | Authored | **Yes** | Optional → `packaging/` | Poetry-based fallback |
| `stop_orae_aevara.bat` | Windows stop script | Runtime | Authored | **Yes** | Optional → `packaging/` | |
| `stop_orae_aevara.sh` | Unix stop script | Runtime | Authored | **Yes** | Optional → `packaging/` | |
| `build_static_frontend.bat` | Wrapper → `scripts/build_static_frontend.py` | Build | Authored | Optional | **Yes** → `packaging/` or `scripts/` | |
| `build_static_frontend.sh` | Wrapper (Unix) | Build | Authored | Optional | **Yes** | |
| `build_embedded_python.bat` | Wrapper → embedded Python builder | Build | Authored | Optional | **Yes** | |
| `build_orae_aevara_package.bat` | Wrapper → package assembler | Build | Authored | Optional | **Yes** | |
| `build_orae_aevara_release.bat` | Wrapper → release bundle builder | Build | Authored | Optional | **Yes** | |
| `build_art.log` | Artifact build log | Development | **Yes** | No | **Yes** → `legacy/scratch/` or delete | Temporary build output |
| `compile_tmp.log` | Empty compile log | Development | **Yes** | No | **Yes** → remove | Zero-byte file |
| `phase14_full.log` | Phase 14 certification log | Certification | **Yes** | No | **Yes** → `legacy/scratch/` | Historical certification run |
| `diag.txt` | Empty diagnostic file | Development | **Yes** | No | **Yes** → `legacy/scratch/` | Zero-byte |
| `swas_hist.txt` | Empty SWAS histogram output | Development | **Yes** | No | **Yes** → `legacy/scratch/` | Zero-byte |
| `.startup_verify.txt` | Startup verification notes | Development | **Yes** | No | **Yes** → `legacy/scratch/` | |
| `python-3.10.11-embed-amd64.zip` | Downloaded embeddable Python archive | Build | **Yes** | No | **Yes** → build cache / delete | Regenerated by `build_embedded_python.py`; should be gitignored |

**Root file totals:** 24 items (including `.gitignore`)

**Relocation candidates (root files):** 12 (logs, zip, wrappers optional, `main.py`)

---

## Task 5 — Legacy inventory

| Item | Why it exists | Referenced today? | Safe to archive in 21.2? | Notes |
|------|---------------|-------------------|--------------------------|-------|
| `legacy/` | Phase 18B hygiene — moved phase docs, audits, removed UI | Yes — `DATA/paths.py` audit/horizons fallbacks | **Partial** — keep path shims | Permanent design-evolution archive |
| `legacy/docs/` | Historical phase markdown reports | Occasionally | Yes (already archived) | Do not delete — forensic value |
| `legacy/data/audits/` | Generated certification JSON | Via `DATA/paths.py` | Yes (already archived) | Large JSON corpus |
| `legacy/data/horizons/` | Oracle-epoch Horizons snapshots | Via drift-validation helpers | Yes | Superseded by `DATA/horizons/` for active routes |
| `legacy/ui/cosmology_tab/` | Removed Cosmology tab UI | No | Yes | Superseded by Observatory |
| `legacy/scratch/`, `legacy/stray/` | Debug output holding areas | No | Yes | Currently empty or minimal |
| `CALENDAR/_archive/` | Forensics, deprecated reconcilers, SWAS optimizers | Yes — tests + audit scripts import | **Careful** | Required by certification tests; archive only with test updates |
| `CALENDAR/legacy/` | Additional calendar legacy code | Low | Review in 21.2 | Separate from `_archive/` |
| `CALENDAR/models/artifacts/calendar_v1-1-12/` | Pre-promotion certified artifact | Registry lists; not active | **Yes** — move to `legacy/artifacts/` | ~17 MB; not shipped in v1.0.1 package |
| `CALENDAR/models/artifacts/calendar_v1-1-12_refresh/` | Artifact refresh workspace | No | Yes | Build intermediate |
| `AstroApp/calendar_ui_v1/` | Legacy UI folder | No | Yes | Appears empty |
| `AstroApp/calendar_ui_v1_diagnostics/` | UI vs API pipeline diff tooling | No | Yes | Developer-only |
| `packaging/windows/orae_aevara.c` | Phase 20.6 C launcher stub | No | Yes | Superseded by `OraeAevaraLauncher.cs` |
| `main.py` | Early cosmology demo | No | Yes | |
| Root `*.log`, `diag.txt`, `swas_hist.txt` | Local developer runs | No | Yes | |

**Permanent archival recommendation:** Keep `legacy/`, `CALENDAR/_archive/`, and `calendar_v1-1-12` as read-only history unless certification policy explicitly allows removal.

---

## Task 6 — Generated artifacts

| Path | Generated by | Regenerated from | Commit to Git? | Gitignore? | Notes |
|------|--------------|------------------|----------------|------------|-------|
| `frontend/dist/` | `scripts/build_static_frontend.py` | `AstroApp/` + `EXPO_PUBLIC_COSMIC_API_URL` | Optional (bootstrap) | Recommended | Ships in releases; may commit for offline builds |
| `embedded_python/` | `scripts/build_embedded_python.py` | `python-3.10.11-embed-amd64.zip` + pip | **No** | **Yes** | Large; platform-specific |
| `python-3.10.11-embed-amd64.zip` | Download step in embedded builder | python.org | **No** | **Yes** | Build cache |
| `dist/OraeAevara_staging/` | `scripts/build_orae_aevara_package.py` | Runtime sources + embedded Python | **No** | **Yes** | Full staging tree |
| `dist/OraeAevara_v1.0.1/` | `scripts/build_orae_aevara_release.py` | Staging + Inno Setup | **No** | **Yes** | Release bundle output |
| `dist/OraeAevara_v1.0.1/OraeAevara_Portable.zip` | Release builder | Staging directory | **No** | **Yes** | Shippable artifact |
| `dist/OraeAevara_v1.0.1/OraeAevara_Setup.exe` | Inno Setup (`OraeAevara.iss`) | Staging directory | **No** | **Yes** | Requires ISCC on build machine |
| `dist/OraeAevara_v1.0.1/SHA256SUMS.txt` | Release builder | Release files | Optional | **Yes** | Publish alongside releases |
| `packaging/windows/OraeAevara.ico` | `scripts/build_app_icon_ico.py` | `AstroApp/assets/images/icon.png` | Optional | **Yes** | Windows branding |
| `dist/OraeAevara_v101/` | Earlier Phase 20.6 test build | — | **No** | **Yes** | Stale duplicate of staging |
| `dist/OraeAevara/` | Partial failed rebuild | — | **No** | **Yes** | May be incomplete (locked path) |
| `.venv/` | `poetry install` | `pyproject.toml` / `poetry.lock` | **No** | **Yes** | Developer environment |
| `.pytest_cache/` | `pytest` | — | **No** | **Yes** | |
| `.orae_aevara/` | Dev launcher | — | **No** | Recommended | Runtime PID file |
| `AstroApp/node_modules/` | `npm install` | `package-lock.json` | **No** | **Yes** | ~33k files |
| `AstroApp/.expo/` | Expo CLI | — | **No** | **Yes** | |
| `**/__pycache__/` | Python | — | **No** | **Yes** | Throughout repo |
| Root `*.log`, empty `*.txt` | Manual / script runs | — | **No** | Recommended | Relocation candidates |

---

## What ships in Orae Aevara v1.0.1 distributions

Per `scripts/build_orae_aevara_package.py`:

| Included | Excluded |
|----------|----------|
| `runtime/python/` (from `embedded_python/`) | `AstroApp/`, `tests/`, `docs/` (except copied release notes) |
| `runtime/api/`, `COSMOLOGY/`, `CALENDAR/` (trimmed), `CALENDAR_UI_GRID_ADAPTER/` | `CALENDAR/validation/`, `CALENDAR/_archive/`, `calendar_v1-1-12` |
| `runtime/DATA/` (`paths.py` + `reference/elp82b/`) | Full `DATA/horizons/`, `DATA/validation/` |
| `frontend/dist/` | `scripts/` (except launcher copy to `launcher/`) |
| `artifacts/` mirror + `calendar_v1-1-1` | `legacy/`, `DIVINATION/`, `packaging/` sources |
| `OraeAevara.exe`, `OraeAevara.bat`, launcher scripts | Poetry, Node, Expo, Metro |

---

## Phase 21.2 rule (from Phase 21.1)

**Nothing should be moved in Phase 21.2 unless this audit explicitly identified it as a relocation candidate.**

See relocation candidate columns in §Task 2 and archive table in §Task 5.

---

## Related documents

- [`ORAE_AEVARA_REPOSITORY_DEPENDENCY_MAP.md`](ORAE_AEVARA_REPOSITORY_DEPENDENCY_MAP.md) — runtime and build graphs
- [`ORAE_AEVARA_REPOSITORY_HEALTH.md`](ORAE_AEVARA_REPOSITORY_HEALTH.md) — health metrics and cleanup summary
- [`ORAE_AEVARA_RUNTIME_DEPENDENCIES.md`](ORAE_AEVARA_RUNTIME_DEPENDENCIES.md) — Phase 20.4/20.5 runtime classification (prior audit)
