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
# OBS-3DC2 â€” Cosmology Runtime Bundle Injection

**Phase:** OBS-3DC2  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

The Pyodide substrate consumes a `ResolvedRuntimeBundle` as an injected runtime package instead of discovering Pyodide topology. Legacy CDN and filesystem discovery remain as fallback until OBS-3DD.

## Architectural shift

**Before:** substrate discovers Pyodide (CDN, `/artifacts/pyodide/`, repo walk).

**After:** substrate receives a coherent `PyodideRuntimePackage` and executes it. Discovery only runs when no package is injected.

```
cosmologyBackend
      â”‚
      â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
      â”‚                  â”‚
ResolvedRuntimeBundle?   â”‚
      â”‚                  â”‚
      â–¼                  â–¼
PyodideRuntimePackage   Legacy discovery (CDN / artifacts / repo)
      â”‚                  â”‚
      â””â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
               â–¼
      Pyodide substrate â†’ execute()
```

## Files modified

| File | Change |
|------|--------|
| `wasm/pyodide_bridge/runtimePackage.ts` | **New** â€” `PyodideRuntimePackage`, `buildPyodideRuntimePackage`, index URL normalization |
| `wasm/pyodide_bridge/substrate/interface.ts` | `SubstrateInitializeOptions` with `runtimePackage` |
| `wasm/pyodide_bridge/substrate/pyodideSubstrate.ts` | Bundle injection; forwards package to loaders |
| `wasm/pyodide_bridge/substrate/index.ts` | Export injection test hooks |
| `wasm/pyodide_bridge/platform/loadPyodide.web.ts` | Bundle `indexDir` as `indexURL`; CDN fallback unchanged |
| `wasm/pyodide_bridge/platform/loadPyodide.node.ts` | Bundle `indexURL` from resolved paths; npm fallback unchanged; Node index layout normalization for Pyodide index contract |
| `wasm/pyodide_bridge/mount/mountCosmology.web.ts` | Mount from `runtimePackage.cosmologyBundle` |
| `wasm/pyodide_bridge/mount/mountCosmology.node.ts` | Mount from package (filesystem read or URL) |
| `wasm/pyodide_bridge/mount/shared.ts` | `MountOptions.runtimePackage` |
| `AstroApp/src/engine/runtime/backends/cosmologyBackend.ts` | `initialize({ runtimeBundle })`; forwards package to substrate |
| `AstroApp/tests/test_cosmology_runtime_bundle_injection.ts` | **New** test suite |

## Bundle injection path

1. `cosmologyBackend.initialize({ runtimeBundle })` stores bundle and builds `PyodideRuntimePackage` from `bundle.engines.cosmology.*`.
2. `PyodideSubstrate.initialize({ runtimePackage })` passes handles to:
   - `loadPyodideInstance({ runtimePackage })` â€” `pyodide_index_dir` as `indexURL`
   - `mountCosmologySource(pyodide, { runtimePackage })` â€” `cosmology_bundle` zip
3. No witness verification (OBS-3DF).

## Pyodide runtime package members

| Bundle handle | Package field | Role |
|---------------|---------------|------|
| `pyodide_index_dir` | `indexDir` | Pyodide index root |
| `pyodide_js` | `js` | Loader script |
| `pyodide_wasm` | `wasm` | WASM binary |
| `stdlib_dir` | `stdlibDir` | Python stdlib |
| `wheels_dir` | `wheelsDir` | Wheel cache |
| `cosmology_bundle` | `cosmologyBundle` | Scientific package zip |

## Legacy fallback preserved

When no bundle is provided:

- Web: `PYODIDE_INDEX_URL` / jsDelivr CDN
- Web mount: `/artifacts/pyodide/cosmology_bundle.zip` (or env override)
- Node: repo walk of `COSMOLOGY/` or zip fallback
- Node Pyodide: `node_modules/pyodide`

## Tests

`AstroApp/tests/test_cosmology_runtime_bundle_injection.ts`:

| Test | Coverage |
|------|----------|
| `test_bundle_paths_exist` | All cosmology bundle handles exist on disk |
| `test_bundle_priority_skips_discovery` | CDN + `/artifacts/pyodide/` not fetched when bundle provided |
| `test_backend_initialize_and_execute` | Backend init + substrate package + `cosmology.state` |
| `test_legacy_repo_walk_unchanged` | `computeCosmology()` without bundle (repo walk) |

Run:

```bash
cd AstroApp
npx tsx tests/test_cosmology_runtime_bundle_injection.ts
```

## Regression tests

| Test | Result |
|------|--------|
| `test_cosmology_runtime_bundle_injection.ts` | PASS |
| `test_pyodide_cosmology.ts` | PASS |
| `test_calendar_runtime_bundle_injection.ts` | PASS |
| `test_runtime_abi_semantics.ts` | PASS |

## Explicit non-goals (unchanged)

- Runtime shell bootstrap (OBS-3DE)
- CDN / UAEC / `/artifacts/pyodide/` removal (OBS-3DD)
- Witness verification (OBS-3DF)
- Runtime Public ABI changes
- Cosmology Python / scientific package changes

## Confirmation

- **Runtime ABI:** unchanged (`RuntimeKernel`, facade, envelopes)
- **Calendar:** unchanged (OBS-3DC1)
- **Cosmology scientific package:** unchanged (mount rules, Python bridge)
- **Legacy discovery:** intact when bundle omitted
- **Pyodide:** supports bundle-based initialization
