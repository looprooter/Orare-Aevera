# Orae Aevara — Production Build Graph

**Phase CLEAN-18** · Authoritative minimal build chain. Installer Pipeline V2 plugs into this graph.

No certification. No installer. No staging. No manifests. No provenance rebaking.

---

## Build graph

```
scripts/build/build_project.py
        │
        ├─► scripts/build/build_wasm_engine.py
        │         └─► dist/artifacts/wasm/engine.wasm          [CANONICAL WASM]
        │
        ├─► scripts/build/stage_mobile_wasm.py
        │         └─► AstroApp/assets/wasm/          [mobile input mirror]
        │
        ├─► scripts/build/build_static_frontend.py
        │         └─► dist/artifacts/frontend/                   [CANONICAL FRONTEND]
        │
        └─► scripts/build/build_tauri_release.py
                  └─► dist/artifacts/desktop/              [CANONICAL DESKTOP BUNDLE]
```

**END** — no further build steps in production.

---

## Artifact ownership

| Artifact | Canonical path | Producer | Mirrors (copied, not authoritative) |
|----------|----------------|----------|-------------------------------------|
| WASM engine | `dist/artifacts/wasm/engine.wasm` | `build_wasm_engine.py` | `AstroApp/assets/wasm/`, `dist/artifacts/frontend/assets/wasm/`, `dist/artifacts/desktop/assets/` |
| Static UI | `dist/artifacts/frontend/` | `build_static_frontend.py` | `dist/artifacts/desktop/dist/artifacts/frontend/` |
| Desktop shell | `dist/artifacts/desktop/tauri/OraeAevara.exe` | `build_tauri_release.py` | — |

---

## Shared utilities

Python build helpers live in **`buildlib/`** (formerly `release/`).

| Module | Role |
|--------|------|
| `buildlib/wasm_copy.py` | Copy WASM from canonical dist; verify freeze lock |
| `buildlib/hash_utils.py` | SHA256 helpers |
| `buildlib/artifact_scan.py` | Frontend purity scan |
| `buildlib/frontend_export_lock.py` | Export directory guard |
| `buildlib/v1_retired.py` | V1 retirement guard |

The `release/` package is a **compatibility shim** only.

Legacy paths (`frontend/dist`, `dist/wasm`, `dist/desktop-tauri`) are **junction views** to `dist/artifacts/*` for Tauri config and installed runtime — not authoritative copies.

---

## Command

```bash
python scripts/build_project.py
# or
python scripts/build/build_project.py
```

---

## Explicitly out of scope (archived)

- Windows/Linux/iOS/Android platform installers
- CI release gates, certification, provenance rebaking
- Staging trees (`OraeAevara_staging`, `dist/windows/`)
- Install manifests, FPR, runtime identity **writers**

See `_archive/experimental_builds/` and `_archive/installer_pipeline_v1/`.
