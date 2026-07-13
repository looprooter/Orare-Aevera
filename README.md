# Orae Aevara

**Product release:** v1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0 · **Calendar artifact:** `calendar_v1-1-1`

> **Publication notice.** Orae Aevara is published under a **source-available, all-rights-reserved** model. The repository is public to provide transparency into the implementation. Modification, redistribution, derivative works, and commercial use are **not** currently authorized without explicit written permission. See [LICENSE](LICENSE).

---

## What Orae Aevara is

**Orae Aevara** is a deterministic **Aevaran Observatory and Calendar** platform — an offline-first desktop and mobile application built on a **universal WASM production runtime** and **Engine Contract v1**.

Given a single continuous atomic time coordinate (seconds since the Mayan epoch), the system computes a coherent astronomical state — solar and lunar positions, Earth orientation, planetary ephemerides — and derives a certified calendar presentation from that physics layer.

| Property | Description |
|----------|-------------|
| **Deterministic engine** | Same input → same output; golden-replay WASM in production |
| **Offline-first** | Production builds require no network, no local server, no toolchain |
| **Engine Contract v1** | `{ "op", "params" }` JSON envelope — frozen public API |
| **Cross-platform releases** | Windows, Linux, Android, iOS, sealed desktop Tauri shell |
| **Release certification** | Signed manifests, offline seal, CI release gate |

The product is **not** a generic calendar app or a fitted ephemeris lookup table. It is a **time-to-cosmos mapping engine** with a frozen, certified calendar artifact for end-user performance.

| Layer | Package | Role |
|-------|---------|------|
| **Cosmology** | `COSMOLOGY/` | Physical state engine (VSOP87B, ELP lunar theory, IAU precession/nutation) |
| **Calendar** | `CALENDAR/` | Structure compiler: events → cycles → panels → certified artifact |
| **Engine** | `engine/` + `wasm/` | Contract v1 routing; production = `engine.wasm` |
| **UI** | `AstroApp/` → `dist/artifacts/frontend/` | Expo/React source; static export for desktop; native mobile shells |
| **API** | `api/` | **Development only** — FastAPI reference host for debugging |
| **Data** | `DATA/` | Reference ephemeris coefficients, Horizons validation vectors |
| **Divination** | `DIVINATION/` | Future symbolic layer (skeleton; not on v1.0.1 runtime path) |

Scientific focus: **reproducible astronomical computation** from first principles, with explicit separation between physics (COSMOLOGY), calendar policy (CALENDAR), and presentation (AstroApp).

---

## Architecture

Orae Aevara has two distinct runtime modes. **Production** never executes Python engine code or FastAPI. **Development** uses the Python reference engine behind FastAPI for iteration and parity testing.

### Development

```
UI (Expo / static export / Tauri dev shell)
        ↓
   FastAPI (api/)
        ↓
Python Reference Engine (engine/)
        ↓
     COSMOLOGY
        ↓
     CALENDAR
```

Set `ORAE_PRODUCT_RUNTIME=dev` (default in dev scripts). Requires Poetry, Node.js, and optionally Rust for Tauri shell builds.

### Production

```
UI (Tauri / Expo native / static export)
        ↓
   engine.wasm
        ↓
  Engine Contract v1
        ↓
COSMOLOGY (golden reference)
        ↓
     CALENDAR
```

Set `ORAE_PRODUCT_RUNTIME=release`. End-user installers ship **embedded Tauri binary + WASM + static frontend**. Mobile ships **bundled `engine.wasm`**. No HTTP backend, no Python subprocess, no npm at runtime.

### Sealed desktop installer layout

```
OraeAevara/
├── tauri/OraeAevara[.exe]     ← embedded native shell
├── frontend/dist/             ← static WASM UI
├── assets/engine.wasm
├── release/release_manifest.json
├── release/signature.txt
└── OFFLINE_ONLY.flag
```

See [docs/ARCHITECTURE_HISTORY.md](docs/ARCHITECTURE_HISTORY.md) for the evolution from FastAPI-first packaging to universal WASM and release certification. Repository structure and ownership are defined in [docs/REPOSITORY_CONSTITUTION.md](docs/REPOSITORY_CONSTITUTION.md).

---

## Platform support (v1.0.1)

| Platform | Status | Runtime |
|----------|--------|---------|
| **Windows x64** | Supported | Sealed installer + portable ZIP (Tauri + WASM) |
| **Linux x64** | Supported | AppImage / Flatpak (Tauri + WASM) |
| **Android** | Supported | Expo + bundled `engine.wasm` |
| **iOS** | Supported | Expo + bundled `engine.wasm` |
| **macOS (dev)** | Partial | Source runs via Poetry; no certified release bundle |

**End-user requirements:** None beyond the installed application. No Python, Node.js, Rust, or network connection required for normal use.

---

## Quick start — end users

Download **OraeAevara_Setup.exe**, **OraeAevara_Portable.zip**, or platform bundle from [GitHub Releases](https://github.com/PLACEHOLDER/orae-aevara/releases) *(update URL when published)*.

1. Install or extract the release bundle.
2. Launch **Orae Aevara** (Start Menu, desktop shortcut, or `OraeAevara.exe` / `OraeAevara.sh`).
3. The application opens offline — Observatory and Calendar tabs run entirely from bundled WASM.

No server setup, no browser URL, no dependency installation.

See [README_FIRST_RUN.md](README_FIRST_RUN.md) for troubleshooting.

---

## Quick start — developers

**Prerequisites:** Python 3.10+, [Poetry](https://python-poetry.org/), Node.js 18+ (UI rebuild), Rust optional (Tauri/WASM build host).

```bash
git clone https://github.com/PLACEHOLDER/orae-aevara.git
cd OraeAevara

poetry install --with api
poetry run python scripts/orae_aevara_launcher.py validate

# Dev mode — FastAPI + browser or Tauri dev shell
scripts\launchers\start_orae_aevara.bat          # Windows
./scripts/launchers/start_orae_aevara.sh         # Linux / macOS

# Tauri dev shell (native window, FastAPI backend)
scripts\launchers\start_orae_aevara_tauri.bat
```

**Run tests:**

```bash
poetry run pytest tests -q
```

**Rebuild static UI** (after editing `AstroApp/`):

```bash
poetry run python scripts/build_static_frontend.py --runtime-mode release
# implementation: scripts/build/build_static_frontend.py
```

---

## Build pipeline (maintainers)

Minimal production build chain (post CLEAN-17). See `docs/development/BUILD_GRAPH.md`.

```
scripts/build_project.py
        ↓
scripts/build/build_wasm_engine.py      → dist/artifacts/wasm/engine.wasm
        ↓
scripts/build/stage_mobile_wasm.py      → AstroApp/assets/wasm/
        ↓
scripts/build/build_static_frontend.py  → dist/artifacts/frontend/
        ↓
scripts/build/build_tauri_release.py    → dist/artifacts/desktop/
```

```bash
poetry run python scripts/build_project.py
```

Installer Pipeline V1 (certification, Windows installer, staging trees) is retired.
Archived under `_archive/installer_pipeline_v1/`.

**Production build authority:** [docs/development/BUILD_GRAPH.md](docs/development/BUILD_GRAPH.md)

Retired V1 release docs (historical only): [docs/archive/rel0b_retired_release_docs/](docs/archive/rel0b_retired_release_docs/)

---

## Version identity

| Field | Value |
|-------|-------|
| Product release | **1.0.1** |
| Engine contract | **v1** |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

Authoritative constants: `engine/engine_version.py`.

---

## Licensing

| Document | Purpose |
|----------|---------|
| [LICENSE](LICENSE) | Orae Aevara source-available, all-rights-reserved terms |
| [docs/ORAE_AEVARA_THIRD_PARTY_LICENSES.md](docs/archive/ORAE_AEVARA_THIRD_PARTY_LICENSES.md) | Attribution for embedded runtimes, Expo/React, reference data |

**Summary:** Copyright © 2026 Orae Aevara Project. All rights reserved.

---

## Documentation index

| Topic | Document |
|-------|----------|
| **Repository constitution** | [REPOSITORY_CONSTITUTION.md](docs/architecture/REPOSITORY_CONSTITUTION.md) |
| First run (dev + end user) | [README_FIRST_RUN.md](docs/development/README_FIRST_RUN.md) |
| Architecture history | [ARCHITECTURE_HISTORY.md](docs/archive/ARCHITECTURE_HISTORY.md) |
| **Production build graph** | [BUILD_GRAPH.md](docs/development/BUILD_GRAPH.md) |
| Retired V1 release docs | [rel0b_retired_release_docs/](docs/archive/rel0b_retired_release_docs/) |
| Tauri desktop shell | [tauri/README_TAURI.md](tauri/README_TAURI.md) |
| Mobile (Android/iOS) | [mobile/README.md](mobile/README.md) |
| Release notes v1.0.1 | [ORAE_AEVARA_v1_0_1_RELEASE.md](docs/archive/ORAE_AEVARA_v1_0_1_RELEASE.md) |
| Engine contract | [ENGINE_CONTRACT_v1.md](engine/ENGINE_CONTRACT_v1.md) |
| Cosmology engine | [COSMOLOGY/README.md](COSMOLOGY/README.md) |
| Calendar compiler | [CALENDAR/README.md](CALENDAR/README.md) |
| UI source | [AstroApp/README.md](AstroApp/README.md) |

---

## Website

A dedicated project website is **planned** (domain TBD). Release binaries are distributed via **GitHub Releases** for v1.0.1.
