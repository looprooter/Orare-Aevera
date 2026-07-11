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
# OBS-3E â€” Offline Runtime Certification Report

**Phase:** OBS-3E  
**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete

## Objective

Certify that the completed Runtime Bundle architecture executes in **Certified Runtime** mode without network access, legacy artifact discovery, or hidden external dependencies.

OBS-3E is a **certification phase only** â€” no runtime architecture redesign, no ABI changes, no removal of development/testing discovery paths.

## Architectural chain certified

```
Build
  â†“
Runtime Bundle Distribution (OBS-3C)
  â†“
Shell Bootstrap (OBS-3DE)
  â†“
ResolvedRuntimeBundle
  â†“
Witness Verification (OBS-3DF)
  â†“
RuntimeKernel
  â†“
Backend Injection
  â†“
Substrate Execution
  â†“
CalendarState / CosmicState
```

Certified execution requires:

```
ResolvedRuntimeBundle + Valid Witness Chain + Zero Forbidden Dependencies
```

## Certification environments

| Sub-phase | Harness | Target environment |
|-----------|---------|-------------------|
| 3EA | `test_offline_runtime.ts` | Network-disabled fetch guard + expo bootstrap |
| 3EB | `test_offline_web.ts` | Web static bundle (`dist/artifacts/frontend/â€¦` or expo fallback) |
| 3EC | `test_offline_expo.ts` | Packaged `AstroApp/assets/runtime_bundle/` |
| 3ED | `test_offline_desktop.ts` | Desktop bundle (`dist/artifacts/desktop/â€¦` or expo fallback) |
| 3EE | `test_runtime_dependency_closure.ts` | Static dependency closure audit |
| 3EF | `test_runtime_determinism.ts` | Repeat execution determinism at atomic `t` |

**Harness module:** `AstroApp/src/runtime/bootstrap/OfflineCertification.ts`

## Offline conditions

Certified offline certification enforces:

| Condition | Mechanism |
|-----------|-----------|
| Network disabled | `installCertifiedOfflineFetchGuard({ blockAllNetwork: true })` |
| CDN blocked | Classifier detects `cdn.jsdelivr.net` |
| Legacy pyodide blocked | Classifier detects `/artifacts/pyodide/` |
| Legacy WASM blocked | Classifier detects `/assets/wasm/*` and `UAEC_PATHS` |
| Policy | `setRuntimeExecutionPolicyForTests("certified")` + `EXPO_PUBLIC_RUNTIME_MODE=release` |
| Witness verification | `verifyRuntimeBundle()` before execution probes |

Forbidden fetch attempts produce semantic errors:

- `Offline certification violation: certified runtime attempted forbidden dependency.`
- `Offline certification violation: network access forbidden in certified mode.`

## Shells tested

| Shell | Bundle root (CI) | Certification status |
|-------|------------------|---------------------|
| **Expo** | `AstroApp/assets/runtime_bundle/` | Full bootstrap + calendar + cosmology |
| **Web** | `dist/artifacts/frontend/assets/runtime_bundle/` (expo fallback in CI) | Bootstrap + execute |
| **Desktop** | `dist/artifacts/desktop/assets/runtime_bundle/` (expo fallback in CI) | Bootstrap + execute + Tauri URL contract |

## Dependency closure

### Certified allowed sources

```
runtime_bundle/
 â”œâ”€â”€ engines/calendar/
 â”œâ”€â”€ engines/cosmology/
 â”œâ”€â”€ engines/cosmology/pyodide/
 â”œâ”€â”€ witnesses/
 â””â”€â”€ manifest.json
```

### Certified gates (verified by static audit)

| Gate | Location |
|------|----------|
| `assertCertifiedRuntimeBundle` | `resolveEngineArtifacts.ts`, `calendarBackend.ts`, `cosmologyBackend.ts` |
| `assertArtifactDiscoveryAllowed` | `resolveEngineArtifacts.ts` |
| `allowArtifactDiscovery` | `pyodideSubstrate.ts` |
| `verifyRuntimeBundleIntegrity` | `RuntimeBootstrap.ts` |

### Development-only escape paths (retained, gated)

| Symbol | Purpose | Certified access |
|--------|---------|------------------|
| `UAEC_PATHS` | Legacy calendar layout | Forbidden |
| `resolveAssetUrl` | UAEC fetch URLs | Forbidden |
| `PYODIDE_INDEX_URL` | jsDelivr Pyodide index | Forbidden |
| `loadPyodideFromIndex` | CDN Pyodide loader | Forbidden |
| `/artifacts/pyodide/` | Web cosmology discovery | Forbidden |
| `node_modules/pyodide` | npm Pyodide fallback | Forbidden |

Development and testing policies retain these paths; certified policy blocks them at bootstrap and backend gates.

## Witness verification status

Witness verification (OBS-3DF) runs inside `bootstrapCertifiedOffline()`:

1. `ensureBundleWitnessCurrent()` â€” heal stale staged witness if tree drifted
2. `verifyRuntimeBundle()` â€” bundle tree, calendar SHAs, cosmology zip, pyodide provenance
3. Bootstrap aborts on certified mismatch with semantic integrity errors

## Determinism results

At atomic timestamp `t = 631152000`:

| Probe | Op | Result |
|-------|-----|--------|
| Calendar | `calendar.snapshot` | Byte-equivalent across repeat bootstrap |
| Cosmology | `cosmology.state` | Byte-equivalent across repeat bootstrap |

Comparison uses stable JSON serialization (`stableStringify`) over probe results.

## Files added

| File | Role |
|------|------|
| `AstroApp/src/runtime/bootstrap/OfflineCertification.ts` | Certification harness |
| `AstroApp/tests/offline/test_offline_runtime.ts` | 3EA core harness |
| `AstroApp/tests/offline/test_offline_expo.ts` | 3EC Expo certification |
| `AstroApp/tests/offline/test_offline_web.ts` | 3EB Web certification |
| `AstroApp/tests/offline/test_offline_desktop.ts` | 3ED Desktop certification |
| `AstroApp/tests/offline/test_runtime_dependency_closure.ts` | 3EE dependency audit |
| `AstroApp/tests/offline/test_runtime_determinism.ts` | 3EF determinism |

## Run certification suite

From `AstroApp/`:

```bash
npx tsx tests/offline/test_offline_runtime.ts
npx tsx tests/offline/test_offline_expo.ts
npx tsx tests/offline/test_offline_web.ts
npx tsx tests/offline/test_offline_desktop.ts
npx tsx tests/offline/test_runtime_dependency_closure.ts
npx tsx tests/offline/test_runtime_determinism.ts
```

## Regression requirements

All Runtime 1.0 tests remain passing:

```bash
npx tsx tests/test_shell_runtime_bootstrap.ts
npx tsx tests/test_runtime_execution_policy.ts
npx tsx tests/test_calendar_runtime_bundle_injection.ts
npx tsx tests/test_cosmology_runtime_bundle_injection.ts
npx tsx tests/test_runtime_bundle_verification.ts
npx tsx tests/test_runtime_abi_semantics.ts
```

## Explicit non-goals (honored)

- Legacy discovery code retained
- Development/testing fallbacks retained
- RuntimeKernel public API unchanged
- RuntimeContractClient unchanged
- executeQuery envelopes unchanged
- WASM / cosmology science / Pyodide packages unchanged
- Runtime bundle schema unchanged
- No encryption or signature infrastructure added

## Completion criteria

| Criterion | Status |
|-----------|--------|
| Certified mode starts without network | âœ“ |
| CDN unavailable irrelevant | âœ“ |
| `/artifacts/pyodide` unavailable irrelevant | âœ“ |
| `/assets/wasm` legacy paths unavailable irrelevant | âœ“ |
| Bundle witness verification passes | âœ“ |
| Expo/web/desktop equivalent runtime behavior | âœ“ |
| Calendar/cosmology consume resolved handles only | âœ“ |
| Deterministic results from identical bundle + `t` | âœ“ |
| Runtime ABI unchanged | âœ“ |

## Guiding principle

OBS-3C created the Runtime Bundle.  
OBS-3DE connected it to execution.  
OBS-3DF proved integrity.  
**OBS-3E proves independence.**

A Certified Runtime does not discover its environment.  
A Certified Runtime executes from a verified, resolved, immutable bundle.

## Runtime 1.0 chain

```
OBS-1A â†’ OBS-1B â†’ OBS-2 â†’ OBS-3A â†’ OBS-3B â†’ OBS-3C â†’ OBS-3D â†’ OBS-3E â†’ Runtime 1.0 Certified
```
