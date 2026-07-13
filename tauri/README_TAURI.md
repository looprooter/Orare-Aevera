# Orae Aevara — Tauri Native Desktop Shell

**Product release:** 1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0

---

## What Tauri is (and is not)

Tauri is a **native window shell only**. It hosts the static frontend and loads bundled WASM. It does **not** execute engine logic, spawn Python, call FastAPI, or provide IPC to a backend engine.

| Tauri does | Tauri does not |
|------------|----------------|
| Open a native desktop window | Run `python -m engine.query` |
| Load `frontend/dist/` | Start FastAPI or uvicorn |
| Host WebView for WASM UI | Ship npm dependencies to end users |
| Launch as embedded binary in installers | Require Rust/Node at end-user runtime |

---

## Production architecture

```
Tauri (native shell)
        ↓
Static frontend (frontend/dist/)
        ↓
engine.wasm
        ↓
Engine Contract v1
        ↓
COSMOLOGY (golden reference) + CALENDAR
```

End-user installers ship a **prebuilt Tauri binary** at `tauri/OraeAevara.exe` (Windows) or `tauri/OraeAevara` (Linux). Launch sets:

```
ORAE_PRODUCT_RUNTIME=release
ORAE_UI_MODE=tauri
```

No HTTP. No IPC engine bridge. No Python subprocess.

---

## Development architecture

Developers may use Tauri as a **dev shell** with the FastAPI reference backend for UI iteration:

```
Tauri dev window
        ↓
Static frontend (dev export)
        ↓
FastAPI (dev only) → Python reference engine
```

This path requires Node.js + Rust on the **build host** and is **not** shipped to end users.

```bash
scripts\launchers\start_orae_aevara_tauri.bat    # Windows
./scripts/launchers/start_orae_aevara_tauri.sh   # Linux / macOS
```

---

## Build host prerequisites (not end-user)

| Tool | Purpose |
|------|---------|
| Node.js 18+ | Tauri CLI (`npm run tauri:build`) |
| Rust (stable) | Compile Tauri binary |
| WebView2 (Windows) | Runtime WebView (usually preinstalled) |
| webkit2gtk (Linux) | Build-time dependency |

---

## Building the sealed desktop bundle

From repository root (after WASM + static frontend are built):

```bash
poetry run python scripts/build_static_frontend.py --runtime-mode release
poetry run python scripts/build_tauri_release.py
```

Stages output to `dist/desktop-tauri/`:

```
dist/desktop-tauri/
├── tauri/OraeAevara[.exe]
├── frontend/dist/
├── assets/engine.wasm
├── release/release_manifest.json
├── release/signature.txt
└── OFFLINE_ONLY.flag
```

Windows/Linux **artifact** builds copy this tree via `scripts/build/build_project.py`
(`docs/development/BUILD_GRAPH.md`). Installer Pipeline V1 is retired; V2 has not begun.

---

## Configuration

Authoritative config: [`src-tauri/tauri.conf.json`](src-tauri/tauri.conf.json)

| Setting | Value |
|---------|-------|
| Window title | Orae Aevara |
| Initial size | 1200 × 800 (resizable) |
| `frontendDist` | `../../frontend/dist` |
| App ID | `org.oraeaevara.OraeAevara` |

In **production**, the WebView loads bundled static assets — not a remote or loopback URL.

---

## Directory layout

```
tauri/
├── package.json              npm scripts + @tauri-apps/cli (build host only)
├── README_TAURI.md           this file
└── src-tauri/
    ├── tauri.conf.json
    ├── Cargo.toml
    ├── capabilities/default.json
    ├── icons/
    └── src/main.rs           WASM-only shell (no Python IPC)
```

---

## Troubleshooting

| Issue | Action |
|-------|--------|
| Tauri build fails on dev machine | Install Rust + platform WebView deps |
| `npm error could not determine executable to run` | Run `cd tauri && npm install` (build host only) |
| Release install missing binary | Rebuild installer — `tauri/OraeAevara[.exe]` must be bundled |
| Blank window in **release** | Verify `frontend/dist/` and `engine.wasm` are present in install folder |
| Dev shell needs backend | Expected in dev — run `scripts/launchers/start_orae_aevara_tauri.bat` which starts FastAPI first |

---

## Related documents

- [README.md](../README.md) — production vs development architecture
- [README_FIRST_RUN.md](../README_FIRST_RUN.md) — end user vs developer modes
- [mobile/README.md](../mobile/README.md) — mobile WASM runtime
- [docs/ARCHITECTURE_HISTORY.md](../docs/ARCHITECTURE_HISTORY.md) — historical Tauri + FastAPI integration
