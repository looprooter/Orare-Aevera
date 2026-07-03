# Orae Aevara — Architecture History

This document preserves the **evolution** of Orae Aevara's runtime and packaging architecture. Current behavior is documented in [README.md](../README.md). Do not use this file as operational guidance for v1.0.1 releases.

---

## Version reference (current)

| Field | Value |
|-------|-------|
| Product release | **1.0.1** |
| Engine contract | **v1** |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

---

## Timeline

```
Phase 20–21          FastAPI-first production desktop
        ↓
Phase 25.C           Runtime abstraction + cross-platform manifest
        ↓
Phase 26B            Universal WASM — single production runtime
        ↓
Phase 26C            Tauri/mobile Python subprocess removed
        ↓
Phase 26D.1          Sealed self-contained installers (Tauri + WASM)
        ↓
Phase 26D.2          Release certification gate
        ↓
Phase 26D.3          Documentation synchronization
```

---

## Phase 20–21 — FastAPI-first production desktop

Early v1.0.1 packaging treated Orae Aevara as a **local web application**:

```
Launcher → embedded Python → uvicorn (api.server:app) → 127.0.0.1:8000
                                    ↓
                          Static frontend in browser
```

Characteristics:

- End users launched `OraeAevara.exe`, which started **embedded CPython** and ran `launcher/orae_aevara_launcher.py start`.
- The launcher spawned **uvicorn** serving FastAPI on **`http://127.0.0.1:8000`**.
- The system browser opened `/observatory` and `/calendar`.
- Windows installers bundled `runtime/python/`, `api/`, CALENDAR, COSMOLOGY, and embedded Python dependencies.
- `packaging/runtime_manifest.json` tracked embedded runtime versions.
- Build scripts: `build_embedded_python.bat`, `build_orae_aevara_package.bat`, **`build_orae_aevara_release.py`**.

Production engine execution path:

```bash
python -m engine.query   # via FastAPI routes and subprocess bridges
```

This architecture required a **local HTTP server** for all end-user sessions.

---

## Phase 25.C — Runtime abstraction

Introduced formal separation concepts:

- `engine/runtime_selector.py` — route dev vs release
- Unified release manifest (`release/manifest_builder.py`)
- Cross-platform parity tests (Python reference vs WASM)
- `build_release_all.py` began replacing ad-hoc release scripts
- Mobile WASM staging (`stage_mobile_wasm.py`)

FastAPI remained the **default production desktop path** during this phase, but WASM parity gates were added.

---

## Phase 26B — Universal WASM consolidation

**Goal:** Single WASM production runtime across desktop, mobile, and installers.

Changes:

- Production `release` + `wasm` modes route to `WasmEngineRuntime`
- Removed staged Python engine trees from mobile packages
- `build_all_platforms.py` deprecated in favor of `build_release_all.py`
- CI gate unified on `build_release_all.py`
- AstroApp production: `wasmMobileRuntime` only (no embedded HTTP transport)

FastAPI demoted to **development reference host** only.

---

## Phase 26C — Universal WASM enforcement (P0)

Removed remaining production Python engine execution:

- Tauri `main.rs`: removed `engine_query` IPC and `python -m engine.query` subprocess
- Installers: dropped `api/` from packages; entrypoints set `ORAE_PRODUCT_RUNTIME=release`
- `embeddedTransport.ts` disabled/removed for production
- `wasmLoader.ts`: multi-path WASM loading for Tauri/static export
- Launcher release path validates WASM frontend assets instead of embedded Python

Tauri still launched via **npm tauri run** in some installer flows — not yet fully sealed.

---

## Phase 26D.1 — Sealed self-contained installers

**Goal:** Installers contain everything; no npm/cargo/Python at install or launch time.

Sealed layout:

```
tauri/OraeAevara[.exe]
frontend/dist/
assets/engine.wasm
release/release_manifest.json
release/signature.txt
OFFLINE_ONLY.flag
```

- `scripts/tauri_bundle.py` — stage desktop Tauri + WASM tree
- `OraeAevara.bat` / `OraeAevaraLauncher.cs` launch embedded Tauri binary directly
- Linux AppImage AppRun execs `./tauri/OraeAevara`
- Removed embedded Python, `runtime/venv`, and `api/` from installer packages

---

## Phase 26D.2 — Release certification

Transformed CI validation into a **production certification gate**:

```
build_release_all.py
        ↓
verify_release_offline_seal.py
        ↓
verify_release_reproducibility.py
        ↓
ci_release_gate.py
        ↓
dist/release/release_certification.json
dist/release/RELEASE_REPORT.md
```

Gate stages: ENGINE CONTRACT → RUNTIME → PACKAGING → INSTALLER SEAL → OFFLINE SEAL → OPTIONAL WASM PARITY.

Forbidden in production artifacts: `http://`, `127.0.0.1`, `localhost`, `uvicorn`, `FastAPI`, `api.server`, `python -m engine.query`, `npm install`, `cargo build` (as runtime dependencies).

---

## Deprecated artifacts and scripts

| Deprecated | Era | Replacement |
|------------|-----|-------------|
| `build_orae_aevara_release.py` | Phase 20–21 | `build_release_all.py` |
| `packaging/runtime_manifest.json` | Phase 20–21 | `legacy/packaging/runtime_manifest.json` + `release/manifest_builder.py` |
| Legacy verifiers (`verify_embedded_runtime`, etc.) | Phase 20–23 | Removed in 26E; archive copies under `legacy/tools/verification/` |
| Embedded Python build (`build_embedded_python.py`) | Phase 20.6 | Removed in 26E; archive under `legacy/tools/packaging/` |
| Duplicate AppImage wrapper | Phase 23 | Canonical: `packaging/build/build_linux_appimage.sh` only |
| Offline test clusters (25.2 / 26C / enforcement) | Phase 25–26 | `tests/runtime/offline_core.py` (Phase 27A.2) |
| Certification decision scattered across gate/report | Phase 26D–26E | `release/certification.py` sole authority (Phase 27B) |
| Release publication / GitHub dry-run | Phase 27C | `release/artifact_contract.py`, `scripts/dry_run_github_release.py` |
| Sealed build + GitHub publish | Phase 27D | `--sealed-build`, `scripts/github_release_publish.py`, `installer_seal.json` |
| Embedded Python Windows installer | Phase 20–21 | Sealed Tauri + WASM |
| `runtime_manifest.json` in packages | Phase 20–21 | `release/release_manifest.json` |
| FastAPI as production desktop runtime | Phase 20–25 | `engine.wasm` |
| Tauri Python IPC (`engine_query`) | Phase 24–26C | WASM in WebView |
| Mobile Python subprocess engine | Phase 25 | `wasmMobileRuntime` |

---

## Historical dev URLs and ports

Development workflows historically used:

- API: `http://127.0.0.1:8000`
- Health: `GET /health`
- Observatory: `GET /observatory`
- Calendar: `GET /calendar`
- Static UI baked with `EXPO_PUBLIC_COSMIC_API_URL=http://127.0.0.1:8000`

These apply **only to development** with `ORAE_PRODUCT_RUNTIME=dev`. Production releases do not expose or require these endpoints.

---

## Historical launcher behavior

`scripts/orae_aevara_launcher.py` originally:

1. Validated embedded Python + artifact bundle
2. Started `uvicorn api.server:app --host 127.0.0.1 --port 8000`
3. Polled `/health` until ready
4. Opened browser to `/observatory`

Release mode now:

1. Validates bundled WASM + Tauri binary
2. Launches embedded `tauri/OraeAevara[.exe]` with `ORAE_PRODUCT_RUNTIME=release`
3. No HTTP backend, no browser URL

Dev mode retains the FastAPI path for reference engine debugging.

---

## Further reading (phase reports)

Historical phase documents in `docs/` remain as audit records:

- [ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md](ORAE_AEVARA_PHASE20_6_EMBEDDED_RUNTIME.md)
- [ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md](ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md)
- [ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md](ORAE_AEVARA_PHASE20_7_DISTRIBUTION.md)
- [ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md](ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md)

These describe superseded packaging. Consult [README.md](../README.md) for current architecture.
