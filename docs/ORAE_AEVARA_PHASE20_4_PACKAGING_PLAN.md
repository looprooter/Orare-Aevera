# Orae Aevara — Phase 20.4 Packaging Plan

**Date:** 2026-06-25  
**Phase tag:** 20.4  
**Audit type:** Read-only — classification, manifest, layout proposal, roadmap  
**Next phases:** 20.5 (desktop packaging prep), 20.6 (embedded backend)

---

## Current state

| Area | Status |
|------|--------|
| Certified artifact | `calendar_v1-1-1` promoted, Phase 14 PASS |
| Product launcher | Phase 20.3 — single-command start/stop |
| UI productization | Phase 19.1 — Orae Aevara branding |
| App icon | Phase 20.1 — JWST-inspired icon |
| Runtime manifest | `runtime_manifest.json` (this phase) |
| Distribution | **Dev repo layout** — not yet a shrink-wrapped install |

**Architecture unchanged:** Expo client + FastAPI server + frozen artifact on disk.

---

## Task 4 — Proposed package layout (no files moved)

Future install root: **`OraeAevara/`**

```
OraeAevara/
├── OraeAevara.exe              # Future: launcher wrapper (Phase 20.5+)
├── start.bat / start.sh        # → from start_orae_aevara.*
├── stop.bat / stop.sh          # → from stop_orae_aevara.*
├── README_FIRST_RUN.md
├── runtime_manifest.json
│
├── launcher/
│   └── orae_aevara_launcher.py # from scripts/
│
├── api/                        # from api/
│   └── server.py
│
├── runtime/                    # Python source packages
│   ├── COSMOLOGY/              # from COSMOLOGY/
│   ├── CALENDAR/               # from CALENDAR/ (trimmed in 20.6)
│   └── DATA/                   # from DATA/reference/elp82b only (minimal)
│
├── python/                     # Future: embedded venv (Phase 20.6)
│   ├── python.exe
│   └── Lib/site-packages/      # fastapi, uvicorn, pydantic, …
│
├── artifacts/                  # from CALENDAR/models/artifacts/
│   ├── registry.json
│   └── calendar_v1-1-1/        # active bundle only in minimal install
│
├── config/
│   ├── calendar_settings.py    # from CALENDAR/config/
│   ├── event_graph_registry.json
│   └── app.env.example
│
├── frontend/                   # Future: static export OR dev bundle
│   ├── dist/                   # expo export -p web (Phase 20.5)
│   └── assets/images/          # from AstroApp/assets/images/
│
├── logs/                       # Future: API + launcher logs
└── user/                       # Future: overrides, preferences
```

### Repository → package mapping

| Current path | Future package location | Classification |
|--------------|-------------------------|----------------|
| `api/` | `api/` | Runtime |
| `COSMOLOGY/` | `runtime/COSMOLOGY/` | Runtime |
| `CALENDAR/` (code) | `runtime/CALENDAR/` | Runtime (trim live-only subtrees in 20.6) |
| `CALENDAR/models/artifacts/calendar_v1-1-1/` | `artifacts/calendar_v1-1-1/` | Runtime |
| `CALENDAR/models/artifacts/registry.json` | `artifacts/registry.json` | Runtime |
| `CALENDAR/config/` | `config/` | Runtime |
| `DATA/reference/elp82b/` | `runtime/DATA/reference/elp82b/` | Runtime |
| `AstroApp/src/` | baked into `frontend/dist/` | Runtime (post-export) |
| `AstroApp/assets/images/` | `frontend/assets/images/` | Runtime |
| `scripts/orae_aevara_launcher.py` | `launcher/` | Runtime |
| `start_orae_aevara.*` | package root | Runtime |
| `tests/` | **not shipped** | Certification |
| `scripts/` (other) | **not shipped** | Build-time / Dev |
| `docs/` | optional `docs/` or external wiki | Documentation |
| `legacy/` | **not shipped** | Development |
| `calendar_v1-1-12/` | optional `artifacts/archive/` | Development |

---

## Task 5 — Launcher audit (Phase 20.3)

### Runtime assets referenced at launch

| Asset | Referenced by launcher | Required? |
|-------|------------------------|-----------|
| `AstroApp/` + `node_modules/` | Expo spawn | Yes |
| `CALENDAR/models/artifacts/calendar_v1-1-1/` | Validation | Yes |
| `CALENDAR/models/artifacts/registry.json` | Validation | Yes |
| `DATA/reference/elp82b/ELP1` | Validation | Yes |
| `api/server.py` via uvicorn | API start | Yes |
| `CALENDAR/` + `COSMOLOGY/` + `api/` | Poetry import path | Yes |
| `pyproject.toml` / poetry env | `poetry run` | Yes (current toolchain) |

### Development assets — NOT invoked at launch

| Asset | Launcher relationship |
|-------|----------------------|
| `scripts/build_calendar_artifact.py` | Not called |
| `scripts/promote_calendar_artifact.py` | **Mentioned only** in validation error text |
| `tests/` | Not called |
| Certification modules | Not called |
| `scripts/generate_orae_aevara_icon.py` | Not called |
| `legacy/`, diagnostics | Not referenced |

### Toolchain dependencies (external, not repo files)

| Tool | Required at launch |
|------|-------------------|
| Poetry | Yes |
| Node / npm / npx | Yes |
| Python 3.10+ | Yes (via Poetry venv) |

**Verdict:** Launcher references **runtime-only repository assets** for application data. It depends on **development toolchain** (Poetry, npm) — to be replaced by embedded runtime in Phase 20.6.

### Launcher improvement opportunities (future, not this phase)

| Item | Phase |
|------|-------|
| Replace `poetry run` with embedded `python/` | 20.6 |
| Replace `npx expo start` with static `frontend/dist/` | 20.5 |
| Remove error-message reference to `promote_calendar_artifact.py` | 20.5 polish |
| Log to `logs/` directory | 20.5 |

---

## Task 6 — Packaging roadmap

### Phase 20.5 — Desktop packaging preparation (recommended next)

**Goal:** Shrink-wrapped local desktop experience without Electron yet.

| Step | Action |
|------|--------|
| 1 | `npx expo export -p web` → static `frontend/dist/` |
| 2 | Script static file server OR open `dist/index.html` via lightweight HTTP |
| 3 | Package layout per § Proposed package layout |
| 4 | Copy only `runtime_manifest.json` runtime paths |
| 5 | Windows `.bat` → future `.exe` wrapper (PyInstaller on launcher or NSSM) |
| 6 | Document production `EXPO_PUBLIC_COSMIC_API_URL` at **build** time for static export |
| 7 | Add `logs/` rotation for API stdout |

**Deliverable:** Folder zip or installer that runs API + serves static UI — user still needs Python until 20.6.

### Phase 20.6 — Embedded backend strategy

**Goal:** Remove Poetry/Node toolchain requirement for end users.

| Step | Action |
|------|--------|
| 1 | Freeze Python env: `pip freeze` / PyInstaller / embedded CPython |
| 2 | Bundle `fastapi`, `uvicorn`, `COSMOLOGY`, `CALENDAR`, `api` into `python/` |
| 3 | Ship `artifacts/calendar_v1-1-1/` adjacent to embedded interpreter |
| 4 | Ship `DATA/reference/elp82b/` inside runtime |
| 5 | Launcher spawns `python\python.exe -m uvicorn api.server:app` — no Poetry |
| 6 | Optional: prune CALENDAR import graph (live-only modules) for smaller payload |
| 7 | Single-process mode evaluation (static UI + API in one wrapper) |

**Architecture options:**

| Option | Pros | Cons |
|--------|------|------|
| A. Sidecar API + static web | Simple, matches today | Two processes |
| B. FastAPI serves static `dist/` | Single port | Couples release cycles |
| C. Electron/Tauri shell | Native feel | Heavier dependency |

**Recommendation:** A → B for desktop; keep API contract unchanged.

### Phase 20.7+ — Android packaging

| Step | Action |
|------|--------|
| 1 | Add `eas.json`, `android.package` |
| 2 | Hosted HTTPS API (cannot ship 17MB artifact inside APK easily) |
| 3 | OR: on-device API via Chaquopy/Kivy — high effort |
| 4 | Production `EXPO_PUBLIC_COSMIC_API_URL` per build profile |

**Realistic v1 Android:** Expo APK + cloud or LAN-hosted API (see 20.2 blockers).

### Future update mechanism

| Component | Strategy |
|-----------|----------|
| Calendar artifact | Ship new `calendar_vX-Y-Z/` + registry pointer update |
| API / engine | Replace `runtime/` or embedded wheel set |
| Frontend | Replace `frontend/dist/` or OTA via Expo Updates |
| Manifest | Bump `runtime_manifest.json` `manifest_version` |

**Not implemented:** auto-updater, delta patches, or store CI.

---

## Repository cleanup opportunities (documentation only — do not delete)

| Opportunity | Benefit | Risk |
|-------------|---------|------|
| Move `tests/` to CI-only submodule | Smaller distrib | Breaks dev workflow |
| Archive `calendar_v1-1-12/` outside default clone | −17 MB | Historical reference |
| Exclude `legacy/` from distrib manifest | Smaller package | None for runtime |
| Split `CALENDAR/validation/` from runtime wheel | Cleaner import graph | Refactor |
| Replace committed `.env` LAN IP with `.env.example` | Portable first-run | Dev convenience |
| Remove root `*.log` / `diag.txt` from VCS | Cleaner repo | None |
| Point iOS icon to Phase 20.1 asset | Brand consistency | iOS rebuild |

**No files removed in Phase 20.4.**

---

## Acceptance criteria checklist

| Criterion | Status |
|-----------|--------|
| Runtime dependencies completely identified | ✓ `ORAE_AEVARA_RUNTIME_DEPENDENCIES.md` |
| Development-only assets documented | ✓ |
| Runtime manifest created | ✓ `runtime_manifest.json` |
| Proposed packaged directory structure documented | ✓ § Task 4 |
| Launcher verified against runtime-only assets | ✓ § Task 5 |
| Roadmap for 20.5 and 20.6 established | ✓ § Task 6 |
| No application behavior changes | ✓ Audit only |

---

## Phase 20.3 → 20.4 → 20.5 → 20.6 flow

```mermaid
flowchart LR
    D3[20.3 Launcher]
    D4[20.4 Manifest + Audit]
    D5[20.5 Static UI + Layout]
    D6[20.6 Embedded Python]
    D7[20.7 Android EAS]

    D3 --> D4
    D4 --> D5
    D5 --> D6
    D6 --> D7
```

---

## Related documents

- [Runtime dependencies](ORAE_AEVARA_RUNTIME_DEPENDENCIES.md)
- [`packaging/runtime_manifest.json`](../packaging/runtime_manifest.json)
- [Packaging inventory (20.2)](ORAE_AEVARA_PACKAGING_INVENTORY.md)
- [Release readiness (20.2)](ORAE_AEVARA_PHASE20_2_RELEASE_READINESS.md)
- [First run guide](../README_FIRST_RUN.md)
