# Installer Pipeline V1 — Retirement (Phase CLEAN-14)

## Status

**RETIRED** — frozen permanently in `_archive/installer_pipeline_v1/`.

Installer Pipeline V2 will replace this system. V2 is **not implemented** in CLEAN-14.

## What V1 contained

V1 was a multi-layer certification and packaging pipeline:

| Layer | Responsibility |
|-------|----------------|
| Frontend provenance (FPR) | `.orae-frontend-provenance.json`, entry bundle certification |
| Frontend rebaking | `frontend_bake_sync.py` — rebake runtime identity into entry JS |
| Runtime identity | `runtime_identity.json` generation and parity gates |
| Tauri embed certification | TER stamp, embedded frontend cert, embed parity |
| Install manifest | `install_manifest.json` writer and validation |
| Installer sealing | Package layout verification, release metadata embedding |
| Provenance gate | Pre-installer hard gate (`build_provenance_gate.py`) |
| Windows installer | Inno Setup assembly, portable ZIP, C# launcher |
| Package assembly | `build_orae_aevara_package.py`, staging tree mutation |

## Why it was retired

V1 accumulated too many responsibilities in one chain. Certification, rebaking, manifest writing,
sealing, and installer assembly were tightly coupled — making the system hard to reason about and
prone to ordering bugs (e.g. manifest written after FPR certification shifting tree hashes).

CLEAN-13 established repository topology. CLEAN-14 removes V1 from **production authority** so
Pipeline V2 can be built on a clean foundation.

## Active production build chain (post CLEAN-14)

```
scripts/build_wasm_engine.py      → dist/wasm/engine.wasm
scripts/stage_mobile_wasm.py    → AstroApp/assets/wasm/
scripts/build_static_frontend.py → frontend/dist/
scripts/build_tauri_release.py   → dist/desktop-tauri/
```

Supporting modules:
- `release/wasm_sync.py` — certified WASM copy only
- `release/v1_retired.py` — retirement guard

## What was NOT modified

- CALENDAR / COSMOLOGY / calendar.ast
- WASM generation logic (build_wasm_engine.py)
- Tauri runtime source (tauri/src-tauri/src/)
- AstroApp application logic
- Install root / runtime identity **runtime readers** (TS) — only Python **writers** retired

## V2 responsibilities (planned, not implemented)

Installer Pipeline V2 will own:

- Deterministic artifact certification (single pass, no rebaking)
- Install manifest and runtime identity (if still needed)
- Windows/Linux installer assembly
- Provenance gates as explicit pipeline stages with clear inputs/outputs

## Archived paths

- `_archive/installer_pipeline_v1/scripts/` — V1 orchestration scripts
- `_archive/installer_pipeline_v1/release/` — V1 certification modules
- `_archive/installer_pipeline_v1/packaging/windows/` — Inno Setup + C# launcher

Invoking retired scripts or `release.*` stub modules raises `InstallerPipelineV1RetiredError`.
