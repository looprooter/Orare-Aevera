# Orae Aevara iOS Release Pipeline (Phase 25.C7)

1. `poetry run python scripts/stage_mobile_wasm.py`
2. `cd AstroApp && eas build -p ios --profile production`
3. Artifact: `dist/ios/OraeAevara-v1.0.1.ipa`

Runtime: EXPO_PUBLIC_RUNTIME_MODE=wasm (offline WASM engine only)
