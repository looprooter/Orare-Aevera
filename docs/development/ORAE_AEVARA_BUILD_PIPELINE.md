# Orae Aevara — Build Pipeline

**Product release:** 1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0

---

## Overview

Orae Aevara uses a **single release orchestrator** that produces cross-platform, offline-certified artifacts. Production runtime is **universal WASM** (`engine.wasm`). FastAPI and the Python reference engine are **development-only**.

---

## Release pipeline (authoritative)

```
scripts/build_release_all.py
        ↓
scripts/verify_release_offline_seal.py --write-report --strict
        ↓
scripts/verify_release_reproducibility.py
        ↓
scripts/ci_release_gate.py
        ↓
Signed certified release
```

### Master command

```bash
poetry run python scripts/build_release_all.py
```

### Build stages (inside `build_release_all.py`)

| Stage | Script | Output |
|-------|--------|--------|
| WASM engine | `build_wasm_engine.py` | `dist/wasm/engine.wasm` |
| Mobile WASM staging | `stage_mobile_wasm.py` | `AstroApp/assets/wasm/` |
| Static frontend (release) | `build_static_frontend.py --runtime-mode release` | `frontend/dist/` |
| Tauri desktop bundle | `build_tauri_release.py` | `dist/desktop-tauri/` |
| Windows installer | `build_windows_installer.py` | `dist/windows/` |
| Linux release | `build_linux_release.py` | `dist/linux/` |
| Android | `build_android_release.py` | `dist/android/` |
| iOS | `build_ios_release.py` | `dist/ios/` |
| Release tree | `stage_release_tree.py` | `dist/release/v1.0.1/` |
| CI gate | `ci_release_gate.py` | Certification pass/fail |

Skip flags: `--skip-windows`, `--skip-linux`, `--skip-android`, `--skip-ios`, `--skip-wasm`, `--skip-frontend`, `--skip-gate`.

---

## Runtime modes

| Mode | Environment | Engine |
|------|-------------|--------|
| **Development** | `ORAE_PRODUCT_RUNTIME=dev` | FastAPI → Python reference engine |
| **Production** | `ORAE_PRODUCT_RUNTIME=release` | `engine.wasm` (Contract v1) |

Mobile: `EXPO_PUBLIC_RUNTIME_MODE=dev|wasm` mirrors the same split.

---

## Development commands

### Python / reference engine

```bash
poetry install --with api
poetry run python scripts/orae_aevara_launcher.py validate
scripts\launchers\start_orae_aevara.bat          # Windows — FastAPI dev
./scripts/launchers/start_orae_aevara.sh         # Linux / macOS
```

### Static frontend

```bash
cd AstroApp && npm install
npx expo start                 # Mobile dev
poetry run python scripts/build_static_frontend.py --runtime-mode release
```

#### Release precondition — `frontend/dist` must be unlocked

Before a release static frontend build, ensure nothing holds a lock on `frontend/dist`. Expo `export --clear` removes that directory; if another process has it open, the export fails and WASM synchronization never runs, leaving stale assets that can be embedded into the Tauri executable.

Before building:

- OraeAevara.exe must not be running.
- No Tauri dev instance.
- No Explorer window open inside `frontend/dist`.
- No editor actively locking the directory.

Check without starting a build:

```bash
poetry run python scripts/check_frontend_dist_lock.py
```

If locked, `build_static_frontend.py` aborts **before** Expo with `FRONTEND_EXPORT_DIRECTORY_LOCKED` (exit code 2). The release pipeline remains fail-fast; this only makes the failure deterministic and self-explanatory.

Optional: install [Sysinternals Handle](https://learn.microsoft.com/en-us/sysinternals/downloads/handle) and ensure `handle.exe` is on `PATH`, or set `HANDLE_EXE` to its full path. When present, lock diagnostics include owning process names and PIDs from Handle output (in addition to Restart Manager).

Check lock status:

```bash
poetry run python scripts/check_frontend_dist_lock.py
```

### Tauri (build host)

```bash
cd tauri && npm install
poetry run python scripts/build_tauri_release.py
scripts\launchers\start_orae_aevara_tauri.bat    # Dev shell + FastAPI
```

---

## Certification outputs

After verification:

| Artifact | Path |
|----------|------|
| Release tree | `dist/release/v1.0.1/` |
| Certification JSON | `dist/release/release_certification.json` |
| Release report | `dist/release/RELEASE_REPORT.md` |
| Manifest | `dist/release/v1.0.1/manifest.json` |
| Signature | `dist/release/v1.0.1/signature.txt` |

---

## Version identity

| Field | Value |
|-------|-------|
| Product release | **1.0.1** |
| Engine contract | **v1** |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

Constants: `engine/engine_version.py`.

---

## Related documents

- [RELEASE_TOOLCHAIN_SETUP.md](RELEASE_TOOLCHAIN_SETUP.md) — multi-platform build-host toolchain (install + verify-only)
- [ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md](ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md)
- [ARCHITECTURE_HISTORY.md](ARCHITECTURE_HISTORY.md)
- [README.md](../README.md)
