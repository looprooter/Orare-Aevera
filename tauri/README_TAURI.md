# Orae Aevara — Tauri Native Desktop Shell (Phase 24 / 26B)

**Product version:** v1.0.1  
**Scope:** Native window — production engine runtime is **WASM only** (Phase 26B)

---

## What this is

The `tauri/` directory adds a **native desktop shell** around the Orae Aevara UI. The certified calendar artifact and Engine Contract v1 are unchanged.

| Layer | Role |
|-------|------|
| **Static UI** (`frontend/dist/`) | Expo export — loads bundled `engine.wasm` in release mode |
| **WASM engine** (`dist/wasm/engine.wasm`) | Production execution layer (Contract v1) |
| **Tauri** (`tauri/src-tauri/`) | Native window hosting the static UI |

**Dev mode** may still use FastAPI on `127.0.0.1:8000` for debugging. **Release builds** do not depend on HTTP or FastAPI.

---

## Architecture (release)

```
build_release_all.py
        ↓
frontend/dist/  +  engine.wasm  +  release_manifest.json
        ↓
Tauri native window (optional shell)
        ↓
wasmMobileRuntime → engine.wasm (offline)
```

### Engine entry (production)

- Contract v1: `{ op, params }` → WASM `engine_query`
- No FastAPI, no Python mobile subprocess, no staged Python tree

---

## Prerequisites

### Runtime (same as dev install)

- Python 3.10+ with Poetry dependencies (`poetry install --with api`)
- Static frontend export at `frontend/dist/`
- Certified artifact `calendar_v1-1-1`

### Tauri toolchain (shell only)

- [Node.js](https://nodejs.org/) 18+
- [Rust](https://www.rust-lang.org/tools/install) (stable)
- Platform WebView dependencies:
  - **Windows:** WebView2 (usually preinstalled on Windows 10+)
  - **Linux:** `webkit2gtk`, `libayatana-appindicator` (distro packages)

---

## Quick start

### 1. Install Tauri CLI dependencies (required once)

```bash
cd tauri
npm install
```

Or double-click **`tauri.bat`** / **`start_orae_aevara_tauri.bat`** in the repo root — they run `npm install` automatically on first launch.

Without this step, you may see: `npm error could not determine executable to run`.

### 2. Generate icons (once, or after icon change)

From repository root:

```bash
poetry run python scripts/generate_tauri_icons.py
```

### 3. Launch with native window

From repository root:

```bash
# Windows
start_orae_aevara_tauri.bat

# Linux / macOS
chmod +x start_orae_aevara_tauri.sh
./start_orae_aevara_tauri.sh
```

This sets `ORAE_UI_MODE=tauri`, starts the API, waits for readiness, then opens the Tauri window.

### Manual Tauri (API already running)

```bash
cd tauri
npm run tauri:run
```

### Development iteration

With API already running on port 8000:

```bash
cd tauri
npm run tauri:dev
```

---

## Configuration

Authoritative config: [`src-tauri/tauri.conf.json`](src-tauri/tauri.conf.json)

| Setting | Value |
|---------|-------|
| Window title | Orae Aevara |
| Initial size | 1200 × 800 (resizable) |
| Entry URL | `http://127.0.0.1:8000/` |
| `frontendDist` | `../../frontend/dist` (build reference) |
| App ID | `org.oraeaevara.OraeAevara` |

The window loads the UI **through FastAPI** so assets (`/_expo/…`) and API calls share the same origin behavior as the browser workflow.

---

## Launcher integration

| Variable | Effect |
|----------|--------|
| `ORAE_UI_MODE=tauri` | Skip `webbrowser.open()`; launch Tauri after API ready |
| *(unset or other)* | Existing browser-based behavior unchanged |

Scripts:

- `start_orae_aevara_tauri.bat` / `.sh` — convenience wrappers
- `start_orae_aevara.bat` / `.sh` — unchanged browser mode

---

## Frontend compatibility

The static export in `frontend/dist/` is used as-is. API calls resolve to `http://localhost:8000` (baked at build time) or `EXPO_PUBLIC_COSMIC_API_URL`. FastAPI CORS already allows all origins.

No `window.open` usage was found in AstroApp source. Tauri webview supports standard `fetch` to loopback.

If the UI fails to reach the API inside Tauri, rebuild the static frontend with an explicit URL:

```bash
EXPO_PUBLIC_COSMIC_API_URL=http://127.0.0.1:8000 poetry run python scripts/build_static_frontend.py
```

---

## Build native installer (optional)

```bash
cd tauri
npm run tauri:run -- --release
```

Release binaries appear under `tauri/src-tauri/target/release/`.

Future packaging phases may bundle Tauri alongside the existing Windows/Linux distributables.

---

## Directory layout

```
tauri/
├── package.json              npm scripts + @tauri-apps/cli
├── tauri.conf.json           pointer stub (authoritative: src-tauri/)
├── README_TAURI.md           this file
└── src-tauri/
    ├── tauri.conf.json
    ├── Cargo.toml
    ├── build.rs
    ├── capabilities/default.json
    ├── icons/                generated from AstroApp icon
    └── src/main.rs
```

---

## What was NOT changed (Phase 24)

- Calendar logic and `calendar_v1-1-1` certification
- Cosmology engine
- FastAPI routes and response schemas
- Existing launcher scripts (browser mode)
- Windows / Linux packaging pipelines

---

## Troubleshooting

| Issue | Action |
|-------|--------|
| `npm error could not determine executable to run` | Run `cd tauri && npm install`, or use `tauri.bat` which installs automatically |
| Tauri fails to build | Install Rust + platform WebView deps |
| Blank window | Ensure API is running: `curl http://127.0.0.1:8000/health` |
| API unreachable in UI | Rebuild static frontend with `127.0.0.1:8000` URL |
| Port 8000 in use | Run `stop_orae_aevara.bat` / `.sh` first |
| Falls back to browser | `ORAE_UI_MODE` not set — use `start_orae_aevara_tauri.*` |

---

## Related documents

- [README_FIRST_RUN.md](../README_FIRST_RUN.md)
- [ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md](../docs/ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md)
- [ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md](../docs/ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md)
