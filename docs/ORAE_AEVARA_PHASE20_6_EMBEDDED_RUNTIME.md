# Orae Aevara — Phase 20.6 Embedded Runtime (v1.0.1)

**Status:** Complete  
**Scope:** Runtime infrastructure only — no changes to Calendar, Cosmology, API contracts, UI, artifact, or certification.

---

## Objective

Convert Orae Aevara from a developer-distributed repo into a **self-contained desktop runtime** that end users can launch without Poetry, pip, virtualenv, Node, Expo, or Metro.

---

## User experience

```
Double-click OraeAevara.bat (or OraeAevara.exe when compiled)
        ↓
Embedded Python starts FastAPI + static UI
        ↓
System browser → Observatory
        ↓
Calendar available at /calendar
```

---

## Runtime architecture

```
OraeAevara/                          ← distributable package root
├── OraeAevara.bat                   ← primary Windows entry (product identity)
├── OraeAevara.exe                   ← optional native stub (build if gcc/cl available)
├── stop_orae_aevara.bat
├── runtime_manifest.json
│
├── launcher/
│   ├── orae_aevara_launcher.py      ← orchestrator
│   └── runtime_layout.py            ← path resolution
│
├── runtime/
│   ├── python/                      ← embedded CPython 3.10 + locked site-packages
│   ├── api/
│   ├── COSMOLOGY/
│   ├── CALENDAR/
│   ├── CALENDAR_UI_GRID_ADAPTER/
│   └── DATA/                        ← paths.py + ELP82B coefficients
│
├── artifacts/                       ← manifest mirror (runtime reads CALENDAR/models/artifacts)
│   ├── registry.json
│   └── calendar_v1-1-1/
│
├── frontend/dist/                   ← Phase 20.5 static export
├── logs/                            ← api.log
└── user/                            ← runtime state (.orae_aevara/runtime.json)
```

### Startup flow

1. `OraeAevara.bat` invokes `runtime/python/python.exe launcher/orae_aevara_launcher.py start`
2. Launcher writes `orae_aevara_runtime.pth` (embedded Python ignores `PYTHONPATH`)
3. Launcher validates artifact, ELP data, static frontend, embedded imports
4. Launcher runs `python.exe -m uvicorn api.server:app --host 127.0.0.1 --port 8000`
5. FastAPI serves static UI via `ORAE_STATIC_FRONTEND_DIR`
6. Browser opens `http://127.0.0.1:8000/observatory`

---

## Embedded Python

| Property | Value |
|----------|-------|
| Version | CPython 3.10.11 embeddable (win-amd64) |
| Location (repo dev) | `embedded_python/` |
| Location (package) | `runtime/python/` |
| Dependencies | `scripts/requirements-embedded.txt` (pinned) |
| Build script | `scripts/build_embedded_python.py` |

**Build-time only:** pip installs FastAPI, uvicorn, pydantic, and transitive deps into the embedded interpreter. End users never run pip.

---

## Packaging builder

```bash
# 1. Build embedded interpreter (once per platform)
poetry run python scripts/build_embedded_python.py

# 2. Ensure static frontend exists (Phase 20.5)
poetry run python scripts/build_static_frontend.py

# 3. Assemble distributable package
poetry run python scripts/build_orae_aevara_package.py
# Output: dist/OraeAevara/
```

Wrappers: `build_embedded_python.bat`, `build_orae_aevara_package.bat`

### What is copied

| Source | Package destination |
|--------|---------------------|
| `embedded_python/` | `runtime/python/` |
| `api/` | `runtime/api/` |
| `COSMOLOGY/` | `runtime/COSMOLOGY/` |
| `CALENDAR/` (minus validation, archive, v1-1-12) | `runtime/CALENDAR/` |
| `CALENDAR_UI_GRID_ADAPTER/` | `runtime/CALENDAR_UI_GRID_ADAPTER/` |
| `DATA/__init__.py`, `paths.py`, `reference/elp82b/` | `runtime/DATA/` |
| `frontend/dist/` | `frontend/dist/` |
| `scripts/orae_aevara_launcher.py` | `launcher/` |

### What is excluded

- `tests/`, `docs/`, `scripts/` (except launcher copy)
- `AstroApp/`, `node_modules/`
- Poetry, `pyproject.toml`, certification suites
- Historical artifact `calendar_v1-1-12`

---

## Launcher modes

| Mode | Detection | Python invocation |
|------|-----------|-------------------|
| **embedded** | `launcher/` under package + `runtime/python/python.exe` | Embedded only |
| **embedded_dev** | Repo root + `embedded_python/python.exe` | Embedded only |
| **dev** | Repo `scripts/` launcher, no embedded | Poetry fallback (developers) |

Packaged users always run **embedded** mode — no Poetry validation.

---

## Runtime verification

**Date:** 2026-06-01  
**Command:** `embedded_python\python.exe scripts\verify_embedded_runtime.py dist\OraeAevara_v101`

| Check | Result |
|-------|--------|
| Packaged `validate` | Pass (embedded layout) |
| `GET /health` | 200 |
| `GET /observatory`, `/calendar` | 200 |
| `GET /calendar/now` | 200 (artifact) |
| `GET /cosmology/live` | 200 |
| Poetry required | **No** |
| Node / Expo / Metro | **No** |

---

## Developer vs end-user

| Tool | Developer | End user (package) |
|------|-----------|-------------------|
| Poetry | Build / dev fallback | **Not required** |
| pip | Embedded build only | **Not required** |
| Node/npm | UI rebuild only | **Not required** |
| Embedded Python | Built once, copied to package | Pre-installed in package |

---

## Update strategy

1. Rebuild static frontend if UI changed (`build_static_frontend.py`)
2. Rebuild embedded Python if API deps changed (`build_embedded_python.py`)
3. Reassemble package (`build_orae_aevara_package.py`)
4. Ship new `dist/OraeAevara/` folder (zip or installer in future phase)

Artifact updates: replace `runtime/CALENDAR/models/artifacts/calendar_v1-1-1/` and sync `artifacts/` mirror + registry.

---

## Remaining work (future phases)

| Item | Phase |
|------|-------|
| Windows installer (MSI/NSIS) | 20.7+ |
| Code-signed `OraeAevara.exe` | 20.7+ |
| Linux / macOS embedded Python | 20.7+ |
| Android / iOS | Later |
| Electron / Tauri | Not planned |

---

## Related files

| Path | Purpose |
|------|---------|
| `scripts/build_embedded_python.py` | Build embedded interpreter |
| `scripts/build_orae_aevara_package.py` | Assemble `OraeAevara/` |
| `scripts/runtime_layout.py` | Layout detection + `.pth` registration |
| `scripts/orae_aevara_launcher.py` | Updated orchestrator |
| `scripts/verify_embedded_runtime.py` | Packaged smoke test |
| `packaging/windows/orae_aevara.c` | Optional `OraeAevara.exe` stub source |
| `scripts/requirements-embedded.txt` | Locked embedded deps |
