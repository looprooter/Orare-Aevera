# Phase 25 / 25.1 / 25.2 — Mobile layer (offline enforced)

Native Android/iOS client in **`AstroApp/`**. Release mode is **sealed offline** — see Phase 25.2 guards and tests.

## Runtime modes

| Mode | Flag | Engine access |
|------|------|---------------|
| **dev** | `EXPO_PUBLIC_RUNTIME_MODE=dev` | FastAPI HTTP (debugging only) |
| **release** | `EXPO_PUBLIC_RUNTIME_MODE=release` | `engine.query` via native bridge only |

**Single engine entry point (release):** `python -m engine.query` (stdin/stdout JSON)

## Verification (Phase 25.2)

```bash
poetry run python scripts/verify_android_offline_mode.py
poetry run python -m pytest tests/test_offline_enforcement.py tests/test_phase25_2_offline_guarantee.py -q
```

## UI contract

Screens under `AstroApp/src/screens/` are **pure renderers** (`src/config/uiContract.ts`).  
All state flows: **embedded engine → transport → UI**.

## Release build

```bash
poetry run python scripts/stage_mobile_engine.py
poetry run python scripts/build_static_frontend.py --runtime-mode release
cd AstroApp && eas build -p android --profile production
```

Desktop release: `start_orae_aevara_release_tauri.bat` (no FastAPI).
