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
# OBS-3DE â€” Shell Runtime Bundle Bootstrap Integration

**Phase:** OBS-3DE  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Wire shell startup to resolve and inject a `ResolvedRuntimeBundle` before Runtime execution begins â€” completing the architectural chain from build through shell bootstrap to substrate consumption.

## Architectural chain (complete)

```
Build
  â†“
Distribution
  â†“
Shell Bootstrap          â† OBS-3DE
  â†“
ResolvedRuntimeBundle
  â†“
Runtime (RuntimeKernel)
  â†“
Backend
  â†“
Substrate
  â†“
Execute
```

The shell resolves. The runtime executes. Substrates consume.

## Shell bootstrap contract

| Function | Role |
|----------|------|
| `detectRuntimeShell()` | expo / web / desktop |
| `resolveShellRuntimeBundle()` | Shell-specific bundle resolution |
| `bootstrapRuntime()` | Resolve + validate + remember bundle |
| `initializeRuntimeFromBundle()` | Shell â†’ RuntimeKernel.initialize |
| `bootstrapAndInitializeRuntime()` | Full chain |

## Files modified / added

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | **New** â€” unified shell bootstrap |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrapProvider.tsx` | **New** â€” eager certified startup gate |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export bootstrap API |
| `AstroApp/src/engine/runtime/kernel/RuntimeKernelCore.ts` | Pass `runtimeBundle` to both backends |
| `AstroApp/src/context/BackendProviderRelease.tsx` | Wire `RuntimeBootstrapProvider` |
| `AstroApp/tests/test_shell_runtime_bootstrap.ts` | **New** test suite |

## Shell integration

### Expo

- Staged root: `AstroApp/assets/runtime_bundle/`
- Native: Metro `require('@/assets/runtime_bundle/manifest.json')` + `buildResolvedRuntimeBundle`
- Node/CI: filesystem via `repoRoot`

### Web

- Static root: `/assets/runtime_bundle/` (via `window.location`)
- Build mirror: `dist/artifacts/frontend/assets/runtime_bundle/`

### Desktop / Tauri

- Same URL contract as web (`resolveDesktopBundleRoot`)
- Build mirror: `dist/artifacts/desktop/assets/runtime_bundle/`

## Runtime initialization

`RuntimeKernelCore.initialize()` accepts optional `runtimeBundle` (internal extension alongside existing `wasmPath`). The kernel stores the bundle and passes it to both `calendarBackend.initialize()` and `cosmologyBackend.initialize()` on eager and lazy init paths.

Public Runtime ABI (`public.ts`) unchanged â€” bootstrap lives in distribution infrastructure, not Tier 1 exports.

## Failure behavior

Certified bootstrap failures emit semantic errors:

- `Runtime bootstrap failed.`
- `Runtime bundle manifest missing.`
- `ResolvedRuntimeBundle unavailable.`

Not legacy discovery paths (`/assets/wasm/...`, `/artifacts/pyodide/...`).

## Bundle parity

All shells produce `orae-resolved-runtime-bundle/v1` descriptors with equivalent:

- `manifest.bundle_id`
- `engines.calendar.*` handles
- `engines.cosmology.*` handles
- witness path references

Shell label differs (`expo` / `web` / `desktop`); artifact layout is identical.

## Tests

| Test | Result |
|------|--------|
| `test_shell_runtime_bootstrap.ts` | PASS |
| `test_runtime_execution_policy.ts` | PASS |
| `test_calendar_runtime_bundle_injection.ts` | PASS |
| `test_cosmology_runtime_bundle_injection.ts` | PASS |
| `test_runtime_abi_semantics.ts` | PASS |

Run:

```bash
cd AstroApp
npx tsx tests/test_shell_runtime_bootstrap.ts
```

## Confirmation

- **Runtime ABI:** unchanged (`public.ts`, envelopes, `executeQuery` semantics)
- **RuntimeKernel behavior:** unchanged semantics; internal bundle propagation only
- **Calendar / cosmology injection:** unchanged (OBS-3DC1/3DC2)
- **Certified runtime:** starts from `ResolvedRuntimeBundle` via shell bootstrap
- **Legacy discovery:** development/testing infrastructure only (OBS-3DD)
- **Witness verification:** not implemented (OBS-3DF)
- **OBS-3DF:** next milestone for integrity/witness certification

## Explicit non-goals (unchanged)

- OBS-3DF witness verification
- OBS-3E offline certification
- Removal of legacy discovery code
- CDN / `/assets/*` removal
