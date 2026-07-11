# OBS-3DD — Runtime Execution Policy & Discovery Retirement

**Phase:** OBS-3DD  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Promote Runtime Bundles to the exclusive execution source for **Certified Runtime**, while relocating legacy artifact discovery into explicit **Development** and **Testing** pathways. No execution semantics change — only ownership of artifact resolution.

## Architectural principle

```
Shell Bootstrap (OBS-3DE)
        ↓
Execution Policy
        ↓
ResolvedRuntimeBundle
        ↓
Backend
        ↓
Substrate → Execute
```

Artifact discovery is no longer part of Runtime execution in certified mode. Discovery code remains as development infrastructure.

## Execution policy

| Policy | Bundle | Discovery |
|--------|--------|-----------|
| **Certified** | Required | Forbidden |
| **Development** | Preferred | Allowed (Metro, hot reload, UAEC, CDN) |
| **Testing** | Optional | Configurable (default on Node CI) |

### Policy resolution

1. Test override (`setRuntimeExecutionPolicyForTests`)
2. `ORAE_RUNTIME_EXECUTION_POLICY` / `EXPO_PUBLIC_RUNTIME_EXECUTION_POLICY`
3. Node test shell → `testing`
4. `__DEV__` → `development`
5. Default → `certified`

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeExecutionPolicy.ts` | **New** — policy types, resolution, assertions |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export policy API |
| `AstroApp/src/engine/resolveEngineArtifacts.ts` | Gate UAEC discovery behind policy |
| `AstroApp/src/engine/runtime/backends/calendarBackend.ts` | Policy-aware artifact resolution |
| `AstroApp/src/engine/runtime/backends/cosmologyBackend.ts` | Policy-aware substrate init |
| `wasm/pyodide_bridge/artifactDiscovery.ts` | **New** — loader/mount discovery gates |
| `wasm/pyodide_bridge/runtimePackage.ts` | `allowArtifactDiscovery` on load options |
| `wasm/pyodide_bridge/mount/shared.ts` | `allowArtifactDiscovery` on mount options |
| `wasm/pyodide_bridge/platform/loadPyodide.*` | CDN/npm gated |
| `wasm/pyodide_bridge/mount/mountCosmology.*` | `/artifacts/pyodide`/repo walk gated |
| `wasm/pyodide_bridge/substrate/*` | Package + discovery flag on init |
| `AstroApp/tests/test_runtime_execution_policy.ts` | **New** — three-mode test suite |

## Certified runtime errors

Certified mode without a bundle throws semantic `RuntimeDeterminismError`:

- `Certified Runtime cannot execute without a resolved bundle. Runtime Bundle required.`
- `Artifact discovery is not permitted in certified runtime.`

Not filesystem paths like `/assets/wasm/engine.wasm not found`.

## What was NOT removed

- `UAEC_PATHS`, bundled JSON imports, Expo require — **development/testing only**
- CDN, `PYODIDE_INDEX_URL`, `/artifacts/pyodide/`, repo walk — **development/testing only**
- All legacy code paths preserved behind policy gates

## Tests

`AstroApp/tests/test_runtime_execution_policy.ts`:

| Group | Coverage |
|-------|----------|
| Certified | Missing bundle fails; discovery never attempted; bundle executes |
| Development | `wasmPath` and repo-walk cosmology succeed |
| Testing | Default Node policy allows legacy pyodide |

### Regression

| Test | Result |
|------|--------|
| `test_runtime_execution_policy.ts` | PASS |
| `test_calendar_runtime_bundle_injection.ts` | PASS |
| `test_cosmology_runtime_bundle_injection.ts` | PASS |
| `test_pyodide_cosmology.ts` | PASS |
| `test_runtime_abi_semantics.ts` | PASS |

## Confirmation

- **Runtime ABI:** unchanged
- **Bundle execution:** canonical for certified runtime
- **Legacy discovery:** available only in development/testing
- **Witness verification:** not added (OBS-3DF)
- **Shell bootstrap:** not implemented (OBS-3DE — next milestone)

## Explicit non-goals (unchanged)

- OBS-3DE shell bootstrap
- OBS-3DF witness verification
- Removal of legacy discovery code
- Removal of CDN or `/assets/*`
