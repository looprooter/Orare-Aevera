# Orae Aevara — First Run Guide

Welcome to **Orae Aevara v1.0.1** — a deterministic, offline-first astronomy, calendar, and observatory application.

This guide covers **two modes only**: developers working from source, and end users running a certified release.

---

## Version identity

| Field | Value |
|-------|-------|
| Product release | **1.0.1** |
| Engine contract | **v1** |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

---

## End user (production release)

### What you get

A **sealed desktop or mobile application** that runs entirely offline:

- Embedded **Tauri** native shell (desktop) or **Expo** native shell (mobile)
- Bundled **`engine.wasm`** — universal production runtime
- Static UI with Observatory and Calendar tabs
- Certified calendar artifact `calendar_v1-1-1` baked into the WASM golden-replay path

No Python. No FastAPI. No local web server. No npm. No network required.

### Requirements

**None.** Install the release bundle for your platform and launch the application.

| Platform | Launch |
|----------|--------|
| **Windows** | `OraeAevara.exe` or Start Menu shortcut after installer |
| **Linux** | AppImage or `OraeAevara.sh` inside the package |
| **Android / iOS** | Install the release APK/IPA from GitHub Releases |

### First launch

1. Install or extract the release artifact.
2. Double-click / tap **Orae Aevara**.
3. The Observatory opens in a native window. Switch to the Calendar tab in the UI.

The application validates bundled WASM assets and release signatures at startup. If verification fails, reinstall from the official release bundle.

### Stopping the application

- **Windows:** Close the window, or run `stop_orae_aevara.bat` in the install folder.
- **Linux:** Close the window, or run `stop_orae_aevara_packaged.sh`.
- **Mobile:** Close the app normally.

### Troubleshooting (end user)

| Issue | Action |
|-------|--------|
| Application does not start | Reinstall from the official release; do not mix files from different versions |
| “Desktop runtime missing” | Reinstall — the Tauri binary must ship inside `tauri/` |
| “WASM engine missing” | Reinstall — `engine.wasm` must be bundled in the release |
| Offline features unavailable | Ensure you installed a **release** build, not a developer source tree |

For release notes see [docs/ORAE_AEVARA_v1_0_1_RELEASE.md](docs/ORAE_AEVARA_v1_0_1_RELEASE.md).

---

## Developer (from source)

### What you are running

Developers use the **Python reference engine** behind **FastAPI** for iteration, plus optional **Expo** / **Tauri dev shell** for UI work. This is **not** the production runtime path.

```
Dev launcher → FastAPI → Python reference engine → COSMOLOGY / CALENDAR
                      ↘ static UI (browser or Tauri dev window)
```

Production builds use `engine.wasm` only. See [README.md](README.md) for the production architecture diagram.

### Requirements

| Tool | Purpose |
|------|---------|
| **Python 3.10+** | Reference engine, build scripts |
| **Poetry** | Dependency management |
| **Node.js 18+** | AstroApp / static frontend rebuild |
| **Rust** (optional) | Tauri shell build on build host only |

### One-time setup

```bash
git clone <repository-url>
cd OraeAevara
poetry install --with api
```

Certified calendar artifact (already in tree):

```
CALENDAR/models/artifacts/calendar_v1-1-1/
CALENDAR/models/artifacts/registry.json  →  "current": "calendar_v1-1-1"
```

Validate the dev environment:

```bash
poetry run python scripts/orae_aevara_launcher.py validate
```

### Launch (development)

**Browser + FastAPI (default dev):**

```bash
# Windows
scripts\launchers\start_orae_aevara.bat

# Linux / macOS
./scripts/launchers/start_orae_aevara.sh
```

**Native Tauri dev window (FastAPI backend still required in dev):**

```bash
scripts\launchers\start_orae_aevara_tauri.bat    # Windows
./scripts/launchers/start_orae_aevara_tauri.sh   # Linux / macOS
```

**Expo mobile dev:**

```bash
cd AstroApp
npm install
npx expo start
```

Set `EXPO_PUBLIC_RUNTIME_MODE=dev` for HTTP transport to the FastAPI reference engine.

### Stop (development)

```bash
scripts\launchers\stop_orae_aevara.bat    # Windows
./scripts/launchers/stop_orae_aevara.sh   # Linux / macOS
```

Or press `Ctrl+C` in the launcher window.

### Rebuild static frontend (after UI changes)

```bash
poetry run python scripts/build_static_frontend.py --runtime-mode release
```

Release-mode export bakes WASM paths for production/Tauri — use this before packaging.

### Release build (maintainers)

```bash
poetry run python scripts/build/build_project.py
```

Produces desktop artifacts under `dist/artifacts/desktop/` (including `tauri/OraeAevara.exe`).

**Authority:** [BUILD_GRAPH.md](./BUILD_GRAPH.md)

Installer Pipeline V1 is retired. Installer Pipeline V2 has not begun.
Historical V1 release docs: [docs/archive/rel0b_retired_release_docs/](../archive/rel0b_retired_release_docs/)

### Troubleshooting (developer)

| Issue | Action |
|-------|--------|
| Poetry not found | Install from https://python-poetry.org/ |
| Missing API dependencies | `poetry install --with api` |
| Static frontend missing | `poetry run python scripts/build_static_frontend.py` |
| Tauri dev shell fails | Install Rust + run `cd tauri && npm install` (build host only) |
| Port conflict in dev | Run stop script first; another process may hold the dev API port |
| Already running | `poetry run python scripts/orae_aevara_launcher.py stop` |

---

## More documentation

- [README.md](../../README.md) — project overview and architecture
- [docs/archive/ARCHITECTURE_HISTORY.md](../archive/ARCHITECTURE_HISTORY.md) — legacy FastAPI-first evolution
- [tauri/README_TAURI.md](../../tauri/README_TAURI.md) — Tauri native shell
- [mobile/README.md](../../mobile/README.md) — Android / iOS WASM runtime
- [BUILD_GRAPH.md](./BUILD_GRAPH.md) — production build authority
- [docs/archive/rel0b_retired_release_docs/](../archive/rel0b_retired_release_docs/) — retired V1 release docs
