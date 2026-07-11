# Orae Aevara — Production Build Graph

**Phase CLEAN-18 · Phase R-2B1** · Authoritative minimal build chain. Installer Pipeline V2 plugs into this graph.

No certification. No installer. No staging. No manifests. No provenance rebaking (beyond release.lock / FPR / TER witnesses).

---

## Build graph

```
scripts/build/build_project.py
        │
        ├─► scripts/build/build_wasm_engine.py
        │         └─► dist/artifacts/wasm/engine.wasm          [CANONICAL WASM / Calendar Backend]
        │
        ├─► scripts/build/stage_mobile_wasm.py
        │         └─► AstroApp/assets/wasm/          [mobile input mirror]
        │
        ├─► buildlib/pyodide_bundle.py
        │   (via scripts/build/build_pyodide_cosmology_bundle.py)
        │         └─► dist/artifacts/pyodide/cosmology_bundle.zip
        │             dist/artifacts/pyodide/.orae-cosmology-bundle-provenance.json
        │             [CANONICAL COSMOLOGY BACKEND]
        │
        ├─► buildlib/uaec.py assemble_unified_bundle()
        │         └─► dist/artifacts/unified/        [UAEC — wasm + cosmology bundle + manifests]
        │
        ├─► scripts/build/build_static_frontend.py
        │         └─► dist/artifacts/frontend/                   [CANONICAL FRONTEND]
        │             mirrors UAEC wasm → assets/wasm/
        │             mirrors cosmology bundle → artifacts/pyodide/
        │
        └─► scripts/build/build_tauri_release.py
                  └─► dist/artifacts/desktop/              [CANONICAL DESKTOP BUNDLE]
                      release.lock.json witnesses both engines
```

**END** — no further build steps in production.

Post-build verification (ARTIFACT-VERIFY-01, read-only):

```
validate_uaec_export.py         → dist/ci/current/uaec_validation_report.json
artifact_integrity_snapshot.py  → dist/ci/current/artifact_snapshot.json
validate_artifacts.py           → dist/ci/current/artifact_validation_report.json
```

These run automatically at the end of `build_project.py` unless `ORAE_SKIP_ARTIFACT_VERIFY=1`.

---

## Artifact ownership

| Artifact | Canonical path | Producer | Mirrors (copied, not authoritative) |
|----------|----------------|----------|-------------------------------------|
| WASM engine (Calendar Backend) | `dist/artifacts/wasm/engine.wasm` | `build_wasm_engine.py` | `AstroApp/assets/wasm/`, `dist/artifacts/unified/`, `dist/artifacts/frontend/assets/wasm/`, `dist/artifacts/desktop/assets/` |
| Cosmology bundle (Cosmology Backend) | `dist/artifacts/pyodide/cosmology_bundle.zip` | `buildlib/pyodide_bundle.py` | `dist/artifacts/unified/`, `dist/artifacts/frontend/artifacts/pyodide/`, embedded desktop frontend export |
| Static UI | `dist/artifacts/frontend/` | `build_static_frontend.py` | `dist/artifacts/desktop/frontend/dist/` |
| Desktop shell | `dist/artifacts/desktop/tauri/OraeAevara.exe` | `build_tauri_release.py` | — |

Runtime fetch URL (unchanged): `/artifacts/pyodide/cosmology_bundle.zip`

---

## Provenance chain (release builds)

| Witness | Scope |
|---------|--------|
| `.orae-cosmology-bundle-provenance.json` | Canonical bundle SHA256 + module count |
| `dist/artifacts/unified/uaec_manifest.json` | SHA256 of all UAEC files including `cosmology_bundle.zip` |
| `dist/artifacts/frontend/.orae-frontend-provenance.json` | FPR — dist tree includes staged pyodide bundle |
| `dist/artifacts/desktop/release.lock.json` | `cosmology.bundle_sha256`, `cosmology_bundle_sha256` in `release_id`, parity `frontend_cosmology_bundle_matches_canonical` |

`cosmology_constants_sha256` in `release.lock.json` continues to witness `COSMOLOGY/utils/constants.py` transport sync (Phase 5H). The bundle SHA witnesses the full Pyodide backend tree.

---

## Shared utilities

Python build helpers live in **`buildlib/`** (formerly `release/`).

| Module | Role |
|--------|------|
| `buildlib/wasm_copy.py` | Copy WASM from canonical dist; verify freeze lock |
| `buildlib/pyodide_bundle.py` | Build cosmology bundle + provenance witness |
| `buildlib/uaec.py` | Unified artifact export contract assembly + mirroring |
| `buildlib/release_lock.py` | Release identity lock (Calendar + Cosmology backends) |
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

Standalone cosmology bundle (also invoked automatically by `build_project.py`):

```bash
python scripts/build/build_pyodide_cosmology_bundle.py
```

---

## Explicitly out of scope (archived)

- Windows/Linux/iOS/Android platform installers
- CI release gates, certification, provenance rebaking
- Staging trees (`OraeAevara_staging`, `dist/windows/`)
- Install manifests, FPR, runtime identity **writers**

See `_archive/experimental_builds/` and `_archive/installer_pipeline_v1/`.
