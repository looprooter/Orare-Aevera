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
# OBS-3DC1 â€” Calendar Runtime Bundle Injection

**Phase:** OBS-3DC1  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Calendar execution can consume a `ResolvedRuntimeBundle` instead of discovering UAEC artifacts. Legacy discovery remains as fallback until OBS-3DD.

## Architectural outcome

```
calendarBackend
        â”‚
        â”œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
        â”‚               â”‚
ResolvedRuntimeBundle?  â”‚
        â”‚               â”‚
        â–¼               â–¼
bundle handles    resolveEngineArtifacts() [legacy UAEC]
        â”‚               â”‚
        â””â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”˜
               â–¼
instantiateWasmEngine()
```

Bundle injection has priority. Legacy discovery is unchanged when no bundle is provided.

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/engine/runtime/backends/types.ts` | Added `BackendInitializeOptions` with optional `runtimeBundle` |
| `AstroApp/src/engine/resolveEngineArtifacts.ts` | Bundle path via `resolveFromRuntimeBundle()`; `ResolveEngineArtifactsOptions`; cache keyed by `bundle_id`; lazy `react-native` / `expo-constants` imports for legacy path only (Node-testable bundle path) |
| `AstroApp/src/engine/runtime/backends/calendarBackend.ts` | Stores injected bundle; passes to `resolveEngineArtifacts` on init and execute |

## Calendar injection path

1. `calendarBackend.initialize({ runtimeBundle })` stores the bundle in module state.
2. `loadWasmInstance` / `resolveEngineArtifacts({ runtimeBundle })` loads:
   - `bundle.engines.calendar.wasm`
   - `bundle.engines.calendar.wasm_manifest`
   - `bundle.engines.calendar.aevara_state`
3. `artifact_pack` handle is exposed by the bundle contract but not loaded separately (embedded in WASM per S17).
4. No witness verification (`bundle_manifest.sha256`, `release.lock`) â€” deferred to OBS-3DF.

## Fallback behavior preserved

- When `runtimeBundle` is omitted, `resolveEngineArtifacts()` executes the existing UAEC discovery path unchanged.
- `wasmPath` Node test override still bypasses bundle and cache.
- `UAEC_PATHS`, platform branching, and bundled JSON imports remain in place.

## Tests added

`AstroApp/tests/test_calendar_runtime_bundle_injection.ts`:

| Test | Coverage |
|------|----------|
| `test_bundle_path_resolves_artifacts` | Bundle handles load wasm, manifest, state; source maps to shell |
| `test_bundle_priority_skips_uaec_discovery` | `UAEC_PATHS` fetch not invoked when bundle provided |
| `test_calendar_backend_initialize_and_query` | Backend init + `calendar.now` via injected bundle |
| `test_legacy_wasm_path_unchanged` | `wasmPath` legacy override still works |

## Regression tests

| Test | Result |
|------|--------|
| `test_calendar_runtime_bundle_injection.ts` | PASS |
| `test_resolved_runtime_bundle.ts` | PASS |
| `test_runtime_abi_semantics.ts` | PASS |
| `test_runtime_import_boundaries.ts` | PASS |

## Explicit non-goals (unchanged)

- Pyodide / cosmology injection (OBS-3DC2)
- Runtime bootstrap wiring / shell bootstrap
- Removal of `/assets/*` or `UAEC_PATHS`
- Runtime Public ABI changes (`RuntimeKernel`, `executeQuery`, envelopes)
- Witness verification (OBS-3DF)

## Confirmation

- **Runtime ABI:** No changes to `RuntimeKernel`, `RuntimeContractClient`, facade, or public API.
- **Cosmology:** `cosmologyBackend` unchanged; ignores `runtimeBundle`.
- **CDN:** No CDN default changes.
