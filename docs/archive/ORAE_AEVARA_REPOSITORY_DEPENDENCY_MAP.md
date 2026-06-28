# Orae Aevara — Repository Dependency Map (Phase 21.1)

**Date:** 2026-06-01  
**Phase:** 21.1 — documentation only  
**Product version:** v1.0.1  
**Authority:** Authoritative runtime and development dependency graphs for the repository.

No files were modified to produce this document.

---

## 1. Runtime dependency map (end user)

This graph describes what runs when an end user launches Orae Aevara v1.0.1 (installed or portable). Behavior is identical across Phase 20.5–20.7; this phase documents only.

### 1.1 High-level flow

```mermaid
flowchart TB
    subgraph entry [User Entry]
        EXE[OraeAevara.exe / OraeAevara.bat]
    end

    subgraph launcher [Launcher]
        L[launcher/orae_aevara_launcher.py]
        RL[launcher/runtime_layout.py]
    end

    subgraph python [Embedded Runtime]
        PY[runtime/python/python.exe]
        PTH[orae_aevara_runtime.pth]
    end

    subgraph api_layer [HTTP Layer]
        API[api/server.py]
        UI[api/static_ui.py]
    end

    subgraph static [Static UI]
        FD[frontend/dist]
    end

    subgraph engines [Engines]
        CAL[CALENDAR]
        COS[COSMOLOGY]
        ADP[CALENDAR_UI_GRID_ADAPTER]
    end

    subgraph data [Data]
        DATA[DATA]
        ART[CALENDAR/models/artifacts/calendar_v1-1-1]
        REG[registry.json]
        ELP[DATA/reference/elp82b]
    end

    subgraph browser [System Browser]
        BR[Observatory / Calendar tabs]
    end

    EXE --> L
    L --> RL
    L --> PY
    PY --> PTH
    PTH --> API
    PY --> API
    API --> UI
    UI --> FD
    BR --> FD
    FD -->|HTTP same origin| API
    API --> CAL
    API --> COS
    CAL --> ADP
    CAL --> ART
    CAL --> REG
    COS --> DATA
    COS --> ELP
    DATA --> ELP
```

### 1.2 Prose description

1. **Entry point** — `OraeAevara.exe` (or `.bat`) starts the launcher in `launcher/`.
2. **Launcher** — `orae_aevara_launcher.py` validates artifact, ELP data, and static frontend; writes `orae_aevara_runtime.pth` so embedded Python can import repo packages; spawns uvicorn.
3. **Embedded Python** — `runtime/python/python.exe` runs `python -m uvicorn api.server:app` with `PYTHONPATH` equivalent via `.pth` file.
4. **API** — `api/server.py` registers HTTP routes for health, cosmology live, calendar queries, observatory diagnostics.
5. **Static UI** — `api/static_ui.py` serves `frontend/dist/` when `ORAE_STATIC_FRONTEND_DIR` is set (Observatory, Calendar HTML/JS).
6. **Browser** — User interacts with static export; all API calls go to `http://127.0.0.1:8000`.
7. **CALENDAR** — `CALENDAR.runtime.get_calendar_api()` serves artifact-backed calendar via `calendar_v1-1-1`.
8. **COSMOLOGY** — `CosmicEngine` + VSOP87/ELP backends power Observatory live output.
9. **DATA** — `DATA/paths.py` resolves reference file locations; `elp82b/` is required at runtime.

### 1.3 Package-level import graph (simplified)

```mermaid
flowchart LR
    api --> CALENDAR
    api --> COSMOLOGY
    CALENDAR --> COSMOLOGY
    CALENDAR --> CALENDAR_UI_GRID_ADAPTER
    CALENDAR --> ARTIFACT[(artifacts/calendar_v1-1-1)]
    COSMOLOGY --> DATA
    DATA --> ELP[elp82b coefficients]
```

### 1.4 Runtime path resolution

| Variable | Set by | Purpose |
|----------|--------|---------|
| `ORACLE_CALENDAR_MODE` | Launcher | `artifact` |
| `ORAE_STATIC_FRONTEND_DIR` | Launcher | Points to `frontend/dist` |
| `ORAE_PACKAGE_ROOT` | Launcher | Package root for diagnostics |
| `orae_aevara_runtime.pth` | Launcher | Adds `runtime/` to embedded Python `sys.path` |

### 1.5 Developer-repo runtime (non-package)

When running from repository root without the `OraeAevara/` package layout:

| Mode | Detection | Python invocation |
|------|-----------|-------------------|
| `embedded_dev` | `embedded_python/python.exe` exists | Embedded interpreter |
| `dev` | No embedded Python | `poetry run uvicorn` (Poetry fallback) |

Same logical dependency graph; paths resolve via `scripts/runtime_layout.py`.

---

## 2. Development dependency map (build pipeline)

This graph describes how v1.0.1 release artifacts are produced. No step is required on end-user machines.

### 2.1 Full release pipeline

```mermaid
flowchart TB
    subgraph sources [Authoring Sources]
        AA[AstroApp/ Expo source]
        API_SRC[api/ CALENDAR/ COSMOLOGY/ DATA/]
        ART_SRC[calendar_v1-1-1 artifact]
        PKG[packaging/ Inno + launcher CS]
    end

    subgraph node [Node Toolchain]
        NPM[npm install]
        EXPO[expo export -p web]
    end

    subgraph python_dev [Python Toolchain]
        POETRY[poetry install]
        EMB_BUILD[build_embedded_python.py]
        ZIP[python-3.10.11-embed-amd64.zip]
        PIP[pip install requirements-embedded.txt]
    end

    subgraph outputs [Intermediate Outputs]
        FD[frontend/dist]
        EP[embedded_python/]
        ICO[OraeAevara.ico]
    end

    subgraph package [Package Assembly]
        PKG_BUILD[build_orae_aevara_package.py]
        STAGING[dist/OraeAevara_staging/]
        EXE_BUILD[build_orae_aevara_exe.py]
        CSC[csc.exe + OraeAevaraLauncher.cs]
    end

    subgraph release [Release Bundle]
        REL[build_orae_aevara_release.py]
        PORT[OraeAevara_Portable.zip]
        INNO[Inno Setup ISCC]
        SETUP[OraeAevara_Setup.exe]
        SHA[SHA256SUMS.txt]
    end

    AA --> NPM --> EXPO --> FD
    ZIP --> EMB_BUILD --> PIP --> EP
    API_SRC --> PKG_BUILD
    ART_SRC --> PKG_BUILD
    FD --> PKG_BUILD
    EP --> PKG_BUILD
    PKG_BUILD --> STAGING
    PKG --> ICO
    ICO --> EXE_BUILD
    CSC --> EXE_BUILD
    EXE_BUILD --> STAGING
    STAGING --> REL
    REL --> PORT
    STAGING --> INNO --> SETUP
    REL --> SHA
```

### 2.2 Static frontend chain

```mermaid
flowchart LR
    A[AstroApp/src] --> B[app.config.js / .env]
    B --> C[EXPO_PUBLIC_COSMIC_API_URL]
    C --> D[build_static_frontend.py]
    D --> E[frontend/dist]
    E --> F[FastAPI static_ui mount]
```

| Step | Script / command | Input | Output |
|------|------------------|-------|--------|
| Install | `cd AstroApp && npm install` | `package-lock.json` | `node_modules/` |
| Export | `build_static_frontend.py` | `AstroApp/`, API URL env | `frontend/dist/` |
| Serve | Launcher + `ORAE_STATIC_FRONTEND_DIR` | `frontend/dist/` | Browser UI |

### 2.3 Embedded Python chain

```mermaid
flowchart LR
    A[poetry.lock api group] --> B[requirements-embedded.txt]
    C[python.org embed zip] --> D[build_embedded_python.py]
    B --> D
    D --> E[embedded_python/]
    E --> F[dist/.../runtime/python/]
```

### 2.4 Package and release chain

| Order | Script | Produces |
|-------|--------|----------|
| 1 | `build_embedded_python.py` | `embedded_python/` |
| 2 | `build_static_frontend.py` | `frontend/dist/` |
| 3 | `build_orae_aevara_package.py` | `dist/OraeAevara_staging/` |
| 4 | `build_app_icon_ico.py` | `packaging/windows/OraeAevara.ico` |
| 5 | `build_orae_aevara_exe.py` | `OraeAevara.exe` in staging |
| 6 | `build_orae_aevara_release.py` | Portable ZIP, release dir, SHA256SUMS |
| 7 | `ISCC.exe OraeAevara.iss` | `OraeAevara_Setup.exe` |

### 2.5 Certification / artifact development chain

```mermaid
flowchart TB
    LIVE[CALENDAR live engine] --> BUILD[build_calendar_artifact.py]
    BUILD --> BUNDLE[calendar_vX-Y-Z/]
    BUNDLE --> PROMOTE[promote_calendar_artifact.py]
    PROMOTE --> REG[registry.json current pointer]
    REG --> CERT[tests/ phase certification]
    CERT --> SHIP[Included in package staging]
```

### 2.6 Documentation generation

Documentation is **authored**, not generated:

| Type | Location | Examples |
|------|----------|----------|
| Architecture | `docs/` | `FRAME_SYSTEMS.md`, `ARCHITECTURE_LOCK.md` |
| Phase reports | `docs/`, `legacy/docs/` | `ORAE_AEVARA_PHASE20_*.md` |
| Release | `docs/` | `ORAE_AEVARA_v1_0_1_RELEASE.md` |
| User guide | Root + package | `README_FIRST_RUN.md` |
| Audit JSON | `scripts/generate_*_audit.py` | Output → `legacy/data/audits/` |

### 2.7 Toolchain summary

| Tool | Role | Required at runtime? |
|------|------|----------------------|
| Poetry | Dev/test dependency management | No (end user) |
| Node/npm/npx | UI rebuild | No |
| Expo | Static export | No |
| .NET `csc.exe` | `OraeAevara.exe` metadata build | No |
| Inno Setup | Windows installer | No |
| Embedded Python | Application runtime | Yes (bundled) |

---

## 3. Cross-reference: repository folder → graph role

| Folder | Runtime graph | Development graph |
|--------|---------------|-------------------|
| `api/` | HTTP + static mount | Source input to package |
| `CALENDAR/` | Calendar + artifact | Artifact build + certification |
| `COSMOLOGY/` | Observatory engine | Source input to package |
| `DATA/` | ELP + path resolution | Reference fetch scripts |
| `CALENDAR_UI_GRID_ADAPTER/` | Panel renderer import | Copied to package |
| `frontend/dist/` | Static UI | Output of Expo export |
| `embedded_python/` | Bundled as `runtime/python/` | Output of embedded builder |
| `AstroApp/` | — | UI source |
| `scripts/` | Launcher only | All build/audit pipelines |
| `packaging/` | — | Installer + EXE sources |
| `tests/` | — | Certification gates |
| `dist/` | — | Release outputs |

---

## Related documents

- [`ORAE_AEVARA_REPOSITORY_AUDIT.md`](ORAE_AEVARA_REPOSITORY_AUDIT.md) — full inventory
- [`ORAE_AEVARA_REPOSITORY_HEALTH.md`](ORAE_AEVARA_REPOSITORY_HEALTH.md) — health summary
- [`ORAE_AEVARA_BUILD_PIPELINE.md`](ORAE_AEVARA_BUILD_PIPELINE.md) — Phase 20.2 build pipeline
- [`ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md`](ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md) — embedded runtime
- [`ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md`](ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md) — distribution
