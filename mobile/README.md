# Orae Aevara — Mobile (Android / iOS)

**Product release:** 1.0.1 · **Engine contract:** v1 · **WASM engine:** 1.0.0 · **Calendar:** calendar_v1-1-1

Native mobile client source lives in **`AstroApp/`**. Production mobile builds are **fully offline** — bundled `engine.wasm` only.

---

## Production architecture

### Android

```
Expo (native shell)
        ↓
engine.wasm (bundled)
        ↓
Engine Contract v1
        ↓
COSMOLOGY (golden reference) + CALENDAR
```

### iOS

Same stack as Android — Expo native shell loading bundled WASM with no backend.

| Property | Production mobile |
|----------|-------------------|
| Engine runtime | `engine.wasm` via `wasmMobileRuntime` |
| Network | Not required |
| Python | Not shipped |
| Embedded subprocess | Disabled |
| FastAPI / HTTP backend | Not used |

Set `EXPO_PUBLIC_RUNTIME_MODE=wasm` in EAS production profiles.

---

## Development architecture (debugging only)

```
Expo dev client
        ↓
FastAPI (reference engine on dev machine)
        ↓
Python reference engine
```

Set `EXPO_PUBLIC_RUNTIME_MODE=dev` for HTTP transport during UI development. This mode is **never** shipped in store/release builds.

---

## Runtime modes

| Mode | Flag | Engine access |
|------|------|---------------|
| **dev** | `EXPO_PUBLIC_RUNTIME_MODE=dev` | FastAPI HTTP → Python reference engine |
| **release / wasm** | `EXPO_PUBLIC_RUNTIME_MODE=wasm` | `wasmMobileRuntime` → bundled `engine.wasm` |

---

## Offline execution

Mobile release builds enforce offline purity:

- WASM engine staged to `AstroApp/assets/wasm/engine.wasm`
- `wasmManifest.json` bundled alongside
- `offlineGuardIOS.ts` / release guards block HTTP fallbacks in production
- No `api/` directory in mobile release artifacts
- No embedded Python engine module execution

Verification:

```bash
poetry run python scripts/stage_mobile_wasm.py
poetry run python scripts/verify_android_offline_mode.py
poetry run pytest tests/test_mobile_wasm_c5.py tests/runtime/test_phase26c_p0_universal_wasm.py -q
```

---

## UI contract

Screens under `AstroApp/src/screens/` are **pure renderers** (`src/config/uiContract.ts`).

All state flows: **WASM engine → transport → UI**. The UI never computes cosmology or calendar logic directly.

---

## Release build

```bash
# Stage WASM into AstroApp assets
poetry run python scripts/stage_mobile_wasm.py

# Build static frontend (shared with desktop)
poetry run python scripts/build_static_frontend.py --runtime-mode release

# EAS cloud/local build
cd AstroApp
eas build -p android --profile production
eas build -p ios --profile production
```

Master pipeline (all platforms):

```bash
poetry run python scripts/build_release_all.py
```

Mobile artifacts land under `dist/android/` and `dist/ios/`, then `dist/release/v1.0.1/`.

---

## Version identity

| Field | Value |
|-------|-------|
| Product release | **1.0.1** |
| Engine contract | **v1** |
| WASM engine | **1.0.0** |
| Calendar artifact | **calendar_v1-1-1** |

---

## Related documents

- [README.md](../README.md) — cross-platform architecture
- [tauri/README_TAURI.md](../tauri/README_TAURI.md) — desktop Tauri shell
- [AstroApp/README.md](../AstroApp/README.md) — Expo project details
- [docs/ARCHITECTURE_HISTORY.md](../docs/ARCHITECTURE_HISTORY.md) — mobile Python subprocess history
