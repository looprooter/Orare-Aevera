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

Post-build verification (ARTIFACT-VERIFY-01, read-only):

```
artifact_integrity_snapshot.py  → dist/ci/current/artifact_snapshot.json
validate_artifacts.py           → dist/ci/current/artifact_validation_report.json
```

These run automatically at the end of `build_project.py` unless `ORAE_SKIP_ARTIFACT_VERIFY=1`.

---

## Artifact ownership

| Artifact | Canonical path | Producer | Mirrors (copied, not authoritative) |
|----------|----------------|----------|-------------------------------------|
| WASM engine | `dist/artifacts/wasm/engine.wasm` | `build_wasm_engine.py` | `AstroApp/assets/wasm/`, `dist/artifacts/frontend/assets/wasm/`, `dist/artifacts/desktop/assets/` |
| Static UI | `dist/artifacts/frontend/` | `build_static_frontend.py` | `dist/artifacts/desktop/frontend/dist/` |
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
| `buildlib/contract_freeze.py` | Contract freeze lock read/write |
| `buildlib/aevara_state.py` | Temporal state lock for WASM build |
| `buildlib/golden_coverage.py` | Golden oracle coverage for WASM build |
| `buildlib/dist_layout.py` | Canonical `dist/artifacts/` paths |

The `release/` package is a **compatibility shim** for tests only — not part of the active build chain.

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
