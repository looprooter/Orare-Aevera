# Phase 25 / 26B — Mobile layer (WASM-only production)

Native Android/iOS client in **`AstroApp/`**. Production builds are **fully offline** — bundled `engine.wasm` only.

## Runtime modes

| Mode | Flag | Engine access |
|------|------|---------------|
| **dev** | `EXPO_PUBLIC_RUNTIME_MODE=dev` | FastAPI HTTP (debugging only) |
| **release / wasm** | `EXPO_PUBLIC_RUNTIME_MODE=wasm` | `wasmMobileRuntime` → `engine.wasm` |

**Production runtime:** bundled WASM engine (`dist/wasm/engine.wasm` staged to `AstroApp/assets/wasm/`).

Mobile release builds do **not** ship Python, spawn subprocesses, or call HTTP backends.

## Verification

```bash
poetry run python scripts/verify_android_offline_mode.py
poetry run python -m pytest tests/test_offline_enforcement.py tests/test_phase25_2_offline_guarantee.py tests/test_mobile_wasm_c5.py -q
```

## UI contract

Screens under `AstroApp/src/screens/` are **pure renderers** (`src/config/uiContract.ts`).  
All state flows: **WASM engine → transport → UI**.

## Release build

```bash
poetry run python scripts/stage_mobile_wasm.py
poetry run python scripts/build_static_frontend.py --runtime-mode release
cd AstroApp && eas build -p android --profile production
```

Master release pipeline: `poetry run python scripts/build_release_all.py`

Desktop release: `scripts/build_release_all.py` / Windows installer (WASM engine host).
