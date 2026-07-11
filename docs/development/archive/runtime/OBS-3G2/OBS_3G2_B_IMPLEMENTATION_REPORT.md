<!-- HISTORICAL_ARCHIVE_NOTICE -->
> # Historical Archive Notice
>
> This document describes a prior Runtime development state.
>
> It is preserved for provenance and engineering history.
>
> It is **NOT** authoritative for Runtime 1.0.
>
> Current Runtime authority: [`docs/runtime/README.md`](../../../../runtime/README.md)

---
# OBS-3G2-B â€” Runtime Bundle Build Pipeline Migration

**Phase:** OBS-3G2-B  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Implemented  
**Date:** 2026-07-10

## Summary

Migrated the Python build factory to treat `dist/runtime_bundle/` as an **immutable certified artifact**: assembled once per `build_project`, then only copied to shells.

Runtime ABI, witness algorithm (hashing), RuntimeKernel, Bootstrap, and scientific behavior are unchanged.

## release.lock decision (G2-B.8)

**Chosen approach:** Stop copying `release.lock.json` into Runtime Bundle witnesses.

- Runtime Bundle identity = execute-safely (manifest + engines + pyodide + tree witness)
- `release.lock.json` remains product-layer (`dist/artifacts/desktop/release.lock.json` + frontend assets copies)
- Eliminates post-bind tree mutation without redesigning release lock or Runtime identity
- FPR tree hash excludes `release.lock.json` (product overlay after provenance)
- `assemble_release_lock` mirrors the lock into both canonical and embedded-desktop frontend `assets/` so artifact validation tree parity holds

## Lifecycle before â†’ after

| Before (A.6) | After (G2-B) |
|--------------|--------------|
| T1 assemble True | **One** `assemble_bundle(rebuild=True)` |
| T2 assemble False inside `stage_all_shell_bundles` | **Removed** â€” stage-only |
| T7 assemble False in frontend | **Removed** â€” `stage_shell_runtime_bundle(WEB)` only |
| Desktop runtime_bundle deleted, not restored | Restaged after Tauri `rmtree` |
| Witness exclude bare name only | Exclude `witnesses/bundle_manifest.sha256` |
| Post-bind `release.lock` copy | **Removed** |
| aevara then freeze | freeze â†’ aevara â†’ freeze refresh |

## Files modified

| File | Change |
|------|--------|
| `buildlib/runtime_bundle.py` | Witness path exclude; no release.lock copy; stage-only APIs; no auto-assemble on stage/resolve |
| `buildlib/release_provenance.py` | Exclude `release.lock.json` from FPR tree hash (product overlay) |
| `buildlib/release_lock.py` | Mirror release.lock into embedded desktop frontend assets |
| `scripts/build/build_project.py` | Single assemble; desktop restage; no post-FPR frontend mutation |
| `scripts/build/build_static_frontend.py` | WEB restage only (no assemble) |
| `scripts/build/assemble_runtime_bundle.py` | Stage-only mode; no double assemble |
| `scripts/build/build_wasm_engine.py` | freeze â†’ aevara â†’ freeze ordering |

## Files added

| File | Purpose |
|------|---------|
| `docs/development/OBS_3G2_B_IMPLEMENTATION_REPORT.md` | This report |

## Contract checklist

| Goal | Status |
|------|--------|
| G2-B.1 Single assemble | âœ“ (`BUILD_PROJECT_OK` log: one `Runtime bundle -> dist/runtime_bundle`) |
| G2-B.2 stage_all stage-only | âœ“ |
| G2-B.3 Canonical immutable after assemble | âœ“ (frontend/tauri/UAEC/release do not write under `dist/runtime_bundle/`) |
| G2-B.4 Shell staging after bind | âœ“ |
| G2-B.5 Desktop restage | âœ“ |
| G2-B.6 Expo matches canonical | âœ“ (shell parity) |
| G2-B.7 Witness exclusion | âœ“ (all shells PASS identity verify) |
| G2-B.8 release.lock | âœ“ stop copy into bundle; product-layer only |
| G2-B.9 aevara ordering | âœ“ |
| G2-B.10 One current tree per shell | âœ“ atomic replace on stage |

## Validation

```
poetry run python scripts/preflight_release_build.py   # PREFLIGHT_RELEASE_BUILD_OK
poetry run python scripts/build_project.py --skip-wasm # BUILD_PROJECT_OK
poetry run python scripts/orae_aevara_launcher.py validate  # passed
dist/artifacts/desktop/tauri/OraeAevara.exe            # present
```

Witness identity verifies on canonical / expo / web / desktop; `assert_shell_bundle_parity()` passes; release parity + artifact validation pass.

## Remaining mutations under `dist/runtime_bundle/` after assembly

**None** in the `build_project` path.

## Deviations

None relative to the OBS-3G2-B implementation contract. `release.lock` is kept out of the Runtime Bundle (product layer), matching the recommended Runtime vs Product identity split without a full Release Package redesign.

