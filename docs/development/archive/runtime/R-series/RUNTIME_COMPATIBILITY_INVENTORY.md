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
# Phase R-5A â€” Runtime Compatibility Inventory

**Mode:** Audit only Â· No implementation Â· No refactoring Â· No code changes  
**Date:** 2026-07-08  
**Authority:** Phase 5F / Phase 5G (frozen) Â· R-2B1 Provenance (frozen) Â· R-3 Runtime Freeze Certification (frozen) Â· R-4 Observability Freeze Certification (frozen)

---

## Part 1 â€” Purpose of R-5

Runtime architecture is **complete and frozen**:

| Domain | Frozen by |
|--------|-----------|
| Execution ownership | R-3F |
| Observation ownership | R-4D |

Compatibility layers remain only because incremental migration (R-3C through R-4C) preserved public call sites and avoided behavioral risk.

**R-5 removes architectural debt â€” it does not discover architecture.**

R-5A inventories every remaining wrapper, shim, and pass-through so R-5B (Public Runtime API Design) and R-5C (Wrapper Retirement) can proceed without further discovery.

---

## Part 2 â€” Compatibility Inventory

| Component | Location | Current Owner / Delegates To | Current Purpose | Permanent API? | Retirement Candidate? |
|-----------|----------|------------------------------|---------------|----------------|----------------------|
| `queryEngine()` | `platform/runtimeEntry.ts` | `getRuntimeTransport()` â†’ `getEngine().apiGet()` | App-layer contract query entry | **App** (evaluate) | **Yes** (R-5C) |
| `getRuntimeTransport()` | `platform/runtimeEntry.ts` | `getEngine()` singleton | Transport singleton wrapper | No | **Yes** |
| `getEngine()` | `engine/core.ts` | `createWasmMobileEngine()` or `createDevEngine()` | Engine facade singleton + dev fork | No | **Yes** (R-5C) |
| `resolveEngineQuery()` | `engine/engineTransport.ts` | `getRuntimeKernel().executeQuery()` | Thin execute delegate | No | **Yes** (R-5C) |
| `engineTransport.ts` | `engine/engineTransport.ts` | Kernel + re-exports | Pass-through + `isCosmologyOp`/`isCalendarOp` aliases | No | **Simplify** (R-5C) |
| `wasmLoader.ts` | `engine/wasmLoader.ts` | `calendarBackend` (`calendarLoadWasmEngine`, `calendarCallWasmEngine`) | Pre-R-3C WASM cache shim + artifact re-exports | No | **Yes** (R-5C) |
| `calendarLoadWasmEngine()` | `calendarBackend.ts` | `loadWasmInstance()` | wasmLoader shim target | No | **Yes** (internalize) |
| `calendarCallWasmEngine()` | `calendarBackend.ts` | `loadWasmInstance()` + `executeWasmQuery` | wasmLoader shim target | No | **Yes** (internalize) |
| `createWasmMobileEngine()` | `wasmMobileRuntime.ts` | `WasmMobileTransport` | Production `EngineFacade` factory | Internal | **Internalize** (keep shell) |
| `WasmMobileTransport` | `wasmMobileRuntime.ts` | `resolveEngineQuery()` + envelope parse/validate | Contract transport shell (real work) | Internal | **Keep** (not a pure wrapper) |
| `wasmMobileQueryRaw()` | `wasmMobileRuntime.ts` | `resolveEngineQuery()` | Parity/test helper | No | **Yes** (no callers) |
| `parseWasmMobileResponse()` | `wasmMobileRuntime.ts` | `parseEngineResponse()` | Legacy test helper | No | **Yes** (no callers) |
| `facade.ts` | `engine/facade.ts` | `queryEngine()` | Typed convenience (`getCalendar`, `apiGet`, â€¦) | **App** (evaluate) | **Evaluate** |
| `facadeDev.ts` | `engine/facadeDev.ts` | `facade.ts` | Dev re-export | No | **Keep** (dev chain) |
| `calendar.ts` | `engine/calendar.ts` | `getEngine().getCalendar()` | Legacy direct engine access | No | **Yes** (orphan barrel) |
| `cosmology.ts` | `engine/cosmology.ts` | `getEngine().apiGet()` | Legacy op-specific helpers | No | **Yes** (orphan barrel) |
| `engine/index.ts` | `engine/index.ts` | Re-exports `core`, `calendar`, `cosmology` | Barrel export surface | No | **Yes** (no app consumers) |
| `wasmEngine.ts` | `engine/wasmEngine.ts` | `wasmLoader` / `callWasmEngine` | `resolveWasmEngine()` + debug logging | No | **Partial** (`resolveWasmEngine` orphan) |
| `resolveWasmEngine()` | `engine/wasmEngine.ts` | `callWasmEngine` | Pre-kernel direct WASM bridge | No | **Yes** (zero callers) |
| `debugLogWasmEngineResolve()` | `engine/wasmEngine.ts` | Env-gated `console.info` | Debug instrumentation | Internal | **Keep** or move to transport |
| `apiClient.ts` | `services/apiClient.ts` | `getEngine()` dynamic import | Legacy service wrapper | No | **Yes** (zero importers) |
| `devTransport.ts` | `engine/devTransport.ts` | HTTP FastAPI | Dev alternate execution chain | Dev-only | **Keep** (out of Runtime 1.0) |
| `core.ts` dev branch | `engine/core.ts` | `createDevEngine()` | Mode fork | Dev-only | **Keep** |
| `wasmTransportCore.ts` | `engine/transport/` | `callWasmEngine` | Node parity test transport | Test-only | **Keep** (tests) |
| `wasmTransportNode.ts` | `engine/transport/` | `wasmEngineCore` direct | Node parity tests | Test-only | **Keep** (tests) |
| `pyodide_web/` | `engine/pyodide_web/` | Unused local Pyodide | Pre-bridge web experiment | No | **Yes** (orphan, zero imports) |
| `hostEngineQuery.ts` | `engine/hostEngineQuery.ts` | Node/window host inject | Dev/CI parity adjacent | Adjacent | **Keep** (not runtime truth) |
| `isCosmologyOp` / `isCalendarOp` | `engineTransport.ts` re-export | `dispatcher` | Legacy alias names | No | **Yes** (zero production consumers) |
| `transportHealthEnvelope` re-export | `engineTransport.ts` | `syntheticHealth.ts` | Convenience re-export | No | **Yes** (import from `runtime/syntheticHealth`) |
| `resetEngineForTests()` | `engine/core.ts` | Clears engine + kernel singletons | Test teardown | Test | **Consolidate** (R-5C) |
| `resetRuntimeTransportForTests()` | `runtimeEntry.ts` | Clears transport singleton | Test teardown | Test | **Consolidate** |
| `resetWasmEngineCacheForTests()` | `wasmLoader.ts` | `resetCalendarBackendForTests` | Test teardown shim | Test | **Yes** (call backend directly) |
| Stale chain comments | `runtimeEntry`, `wasmMobileRuntime`, `wasmLoader`, transport docs | N/A | Pre-R-3E documentation | N/A | **Yes** (R-5D doc cleanup) |

### Frozen Runtime core (not compatibility â€” do not retire)

| Component | Role |
|-----------|------|
| `RuntimeKernel` / `RuntimeKernelCore` | Execution + observation authority |
| `dispatcher` / `routes` | Routing |
| `backendRegistry` / `backendRegistryCore` | Backend identity |
| `calendarBackend` / `cosmologyBackend` | Execution backends |
| `runtime/truth/*` | Observation projections |
| `syntheticHealth.ts` | Synthetic health envelope |
| `uaecHealth.ts` | UAEC health projection (R-4C migrated) |
| `runtimeAttestation.ts` | Attestation projection collector |
| `collectRuntimeTruth.ts` | Canonical observation read |

---

## Part 3 â€” Wrapper Classification

### Type A â€” Permanent Public API (candidates for Runtime 1.0)

| Component | Recommendation |
|-----------|----------------|
| `getRuntimeKernel()` | **Core Runtime 1.0 export** |
| `createRuntimeKernel()` | **Core Runtime 1.0 export** |
| `RuntimeKernel` class | **Core Runtime 1.0 export** |
| `collectRuntimeTruth()` | **Observation API export** |
| `runtime/truth/*` projections | **Observation API export** |
| `runtime/kernel/RuntimeStatus` types | **Observation types export** |

**Note:** App-layer entries (`queryEngine`, `facade`) are **application SDK** candidates, not necessarily Runtime 1.0 kernel API.

### Type B â€” Internal Runtime Facade (real work, should become internal-only)

| Component | Real work performed |
|-----------|---------------------|
| `WasmMobileTransport` | Offline guards, UAEC health branch, envelope parse/validate, contract errors |
| `wasmMobileRuntime.ts` | `EngineFacade` assembly, transport shell |
| `resolveEngineArtifacts.ts` | UAEC artifact loading (provenance-adjacent, not compatibility) |
| `wasmEngineCore.ts` | WASM instantiate + wire protocol |
| `hostEngineQuery.ts` | Dev/CI host bridge metadata |
| `platform/runtimeEntry.ts` | Platform detection, release policy bootstrap, distribution constants |

### Type C â€” Compatibility Shim (exists only because of migration)

| Component |
|-----------|
| `queryEngine()` |
| `getRuntimeTransport()` |
| `getEngine()` |
| `resolveEngineQuery()` |
| `engineTransport.ts` (execute delegate) |
| `wasmLoader.ts` |
| `calendarLoadWasmEngine` / `calendarCallWasmEngine` (public exports) |
| `engine/index.ts` barrel |
| `calendar.ts` / `cosmology.ts` (via `getEngine`) |
| `isCosmologyOp` / `isCalendarOp` re-exports |
| `transportHealthEnvelope` re-export from `engineTransport` |

### Type D â€” Historical Artifact (removal candidates after verification)

| Component | Evidence |
|-----------|----------|
| `resolveWasmEngine()` | Zero importers in `AstroApp/` |
| `apiClient.ts` | Zero importers in `AstroApp/` |
| `wasmMobileQueryRaw()` | Defined only; no callers |
| `parseWasmMobileResponse()` | Defined only; no callers |
| `engine/index.ts` exports | No `from "@/engine/index"` consumers in app |
| `calendar.ts` / `cosmology.ts` | Only re-exported by `engine/index`; app uses `facade` |
| `pyodide_web/` | Zero imports in active tree |
| `resetWasmEngineCacheForTests()` | Shim over `resetCalendarBackendForTests` |

---

## Part 4 â€” Dependency Analysis

### Execution chain (current â€” 6 indirection levels)

```
Application (facade / calendarApi / cosmicApi / screens)
    â†“
queryEngine()                    [runtimeEntry â€” Type C]
    â†“
getRuntimeTransport()            [runtimeEntry â€” Type C]
    â†“
getEngine().apiGet()             [core â€” Type C]
    â†“
WasmMobileTransport.query()      [Type B â€” real shell work]
    â†“
resolveEngineQuery()             [engineTransport â€” Type C]
    â†“
RuntimeKernel.executeQuery()     [FROZEN â€” Type A]
    â†“
Dispatcher â†’ Registry â†’ Backend
```

**Indirection depth:** 4 wrappers before transport shell; 5 before kernel.

**Removing wrappers without changing semantics:** Possible if app calls `getRuntimeKernel().executeQuery()` and transport shell is internalized or merged into a single `RuntimeClient` module.

### Observation chain (post-R-4C â€” clean)

```
RuntimeTruthProvider
    â†“
collectRuntimeTruth()            [Type A]
    â†“
RuntimeKernel.status() / health()
    â†“
projectRuntimeAttestation() etc. [Type A projections]
```

**Indirection depth:** 1 (projection only). No compatibility debt in observation path.

### Key dependency tables

#### `queryEngine()`

| Direction | Dependency |
|-----------|------------|
| **Incoming** | `facade.ts` (all app data access) |
| **Outgoing** | `getRuntimeTransport()` â†’ `getEngine()` |
| **Indirection** | +2 levels before transport |
| **Semantic change if removed** | None if callers use kernel + shell directly |

#### `getEngine()`

| Direction | Dependency |
|-----------|------------|
| **Incoming** | `runtimeEntry`, `calendar.ts`, `cosmology.ts`, `apiClient.ts` (orphan) |
| **Outgoing** | `createWasmMobileEngine()` or `devTransport` |
| **Indirection** | Singleton + mode fork |
| **Semantic change if removed** | Dev mode needs separate entry |

#### `resolveEngineQuery()`

| Direction | Dependency |
|-----------|------------|
| **Incoming** | `wasmMobileRuntime.ts` only |
| **Outgoing** | `getRuntimeKernel().executeQuery()` |
| **Indirection** | Pure pass-through |
| **Semantic change if removed** | None â€” inline kernel call in transport shell |

#### `wasmLoader.ts`

| Direction | Dependency |
|-----------|------------|
| **Incoming** | `wasmEngine.ts` (orphan `resolveWasmEngine`), `wasmTransportCore.ts` (tests), re-exports used by tests |
| **Outgoing** | `calendarBackend` |
| **Indirection** | Pure shim + artifact re-export hub |
| **Semantic change if removed** | Tests must import `calendarBackend` or `wasmEngineCore` directly |

#### `facade.ts`

| Direction | Dependency |
|-----------|------------|
| **Incoming** | `calendarApi.ts`, `cosmicApi.ts`, `CalendarScreen`, `ObservatoryScreen`, `facadeDev` |
| **Outgoing** | `queryEngine()` |
| **Indirection** | +1 typed wrapper |
| **Semantic change if removed** | App imports change; ops unchanged |

---

## Part 5 â€” Public Runtime API Candidates

### Current public surfaces (de facto)

| Surface | Consumers | Layer |
|---------|-----------|-------|
| `@/engine/facade` | UI lib modules, screens | Application |
| `@/platform/runtimeEntry` | `facade.ts` only | Application platform |
| `@/engine/core` `getEngine` | `runtimeEntry`, orphan `calendar`/`cosmology` | Compatibility |
| `@/engine/engineTransport` | `wasmMobileRuntime` only | Compatibility |
| `@/engine/runtime/kernel` | `engineTransport`, `uaecHealth`, `collectRuntimeTruth` | **Frozen Runtime** |
| `@/engine/runtime/truth` | TruthProvider, attestation | **Frozen Runtime** |
| `@/engine/index` | None found | Dead barrel |

### Recommended Runtime 1.0 Public API (R-5B â€” design only)

**Package: `@/engine/runtime` (or `runtime/index.ts` barrel)**

#### Execution

```typescript
// Public
export { getRuntimeKernel, createRuntimeKernel, RuntimeKernel } from "./kernel";
export type { RuntimeKernelOptions } from "./kernel";
export type { RuntimeState } from "./kernel/RuntimeState";
```

#### Observation

```typescript
export { collectRuntimeTruth } from "./truth";
export {
  projectRuntimeAttestation,
  projectUaecHealth,
  projectEngineReady,
  projectOracleExecuting,
  projectCapabilities,
} from "./truth";
export type { RuntimeStatus, RuntimeHealth } from "./kernel/RuntimeStatus";
```

#### Contract types (shared, not ownership)

```typescript
export type { BackendAdapter, BackendId } from "./backends/types";
```

#### Explicitly internal after R-5C

- `engineTransport.ts` (delete or merge into internal transport)
- `wasmLoader.ts`
- `wasmEngine.ts` (`resolveWasmEngine` deleted; debug may move)
- `core.ts` engine singleton (app uses kernel or single `createRuntimeClient()`)
- `calendar.ts` / `cosmology.ts` / `engine/index.ts`

#### Application layer (outside Runtime 1.0 freeze â€” separate decision)

Either:

- **Option A:** Keep `platform/runtimeEntry.queryEngine()` as the **App SDK** entry (documented separately from Runtime 1.0), implemented atop kernel internally; or
- **Option B:** App calls `getRuntimeKernel().executeQuery()` through a thin **contract client** module that owns envelope parse/validate (today's `WasmMobileTransport` work).

**Recommendation:** Option B for Runtime 1.0 purity â€” one internal `RuntimeContractClient` replaces `facade â†’ queryEngine â†’ getEngine â†’ transport â†’ resolveEngineQuery` chain.

---

## Part 6 â€” Compatibility Retirement Candidates

| Component | Why removable | Blockers | Planned phase |
|-----------|---------------|----------|---------------|
| `resolveEngineQuery()` | Pure kernel delegate | `wasmMobileRuntime` import site | **R-5C** |
| `engineTransport.ts` module | Becomes empty after delegate removal | Re-export consumers (`isCosmologyOp`) | **R-5C** |
| `wasmLoader.ts` shim functions | Owns nothing; calendarBackend owns cache | `wasmTransportCore` tests, `wasmEngine.ts` | **R-5C** â€” redirect tests to `wasmEngineCore` |
| `resolveWasmEngine()` | Zero callers | None | **R-5C** / **R-5DÂ½** |
| `apiClient.ts` | Zero callers | None | **R-5DÂ½** |
| `wasmMobileQueryRaw` / `parseWasmMobileResponse` | Zero callers | None | **R-5DÂ½** |
| `engine/index.ts` + `calendar.ts` + `cosmology.ts` | Orphan barrel path | Verify no dynamic imports | **R-5C** |
| `pyodide_web/` | Zero imports | None | **R-5DÂ½** |
| `isCosmologyOp` / `isCalendarOp` aliases | Zero consumers; use `dispatcher` | Grep external repos | **R-5C** |
| `getEngine()` singleton | Replaced by kernel + contract client | Dev mode fork, test teardown | **R-5C** (largest migration) |
| `queryEngine()` | Replaced by app contract client | All `facade` callers | **R-5C** |
| `facade.ts` | Re-implement atop contract client | UI import sites | **R-5C** or keep as App SDK |
| `getRuntimeTransport()` | Only used by `queryEngine` | None after queryEngine retirement | **R-5C** |
| `calendarLoadWasmEngine` public exports | wasmLoader retirement | Test imports | **R-5C** |
| Stale header comments | Misdocument chain | None | **R-5D** |
| `resetWasmEngineCacheForTests` | Shim | Test call sites | **R-5C** |

### Not removable in R-5 (real work or frozen)

| Component | Reason |
|-----------|--------|
| `WasmMobileTransport` | Contract envelope shell â€” real behavior |
| `resolveEngineArtifacts` | UAEC / provenance loading |
| `wasmEngineCore` | WASM substrate |
| `devTransport` | Dev chain (separate from Runtime 1.0) |
| `wasmTransportNode` | Parity tests |
| `runtime/truth/*` | Frozen observation |
| `RuntimeKernel` | Frozen execution |

---

## Part 7 â€” Historical Notes

| Layer | Why it existed | Superseded by |
|-------|----------------|---------------|
| `wasmLoader` cache | Pre-R-3C: WASM singleton lived in loader | `calendarBackend` (R-3C) |
| `engineTransport` inline routing | Pre-R-3D: transport owned dispatch | `dispatcher` + `routes` (R-3D) |
| `engineTransport` execute | Pre-R-3E: transport coordinated backends | `RuntimeKernel.executeQuery()` (R-3E) |
| `getEngine()` singleton | Pre-kernel: single `EngineFacade` for app | `RuntimeKernel` + transport shell |
| `queryEngine()` / `runtimeEntry` | Crystallization: sole app entry marker | Still valid as **app** boundary; redundant as **runtime** boundary |
| `resolveEngineQuery()` | R-3E migration shim | Direct `kernel.executeQuery()` |
| `runtimeAttestation` WASM probes | Pre-R-4C: attestation defined runtime truth | `projectRuntimeAttestation()` (R-4C) |
| `uaecHealth` WASM load | Pre-R-4C: browser shell probed WASM | `projectUaecHealth()` (R-4C) |
| `facade.ts` | Convenience over `queryEngine` | May remain as App SDK |
| `calendar.ts` / `cosmology.ts` | Pre-facade direct `getEngine` helpers | `facade.ts` |
| `wasmEngine.resolveWasmEngine` | Pre-registry direct WASM wire | `RuntimeKernel` path |
| `pyodide_web` | Early web Pyodide experiment | `wasm/pyodide_bridge` |
| `apiClient.ts` | Legacy service indirection | `facade.ts` (never migrated consumers) |

---

## Part 8 â€” No-Code Verification

### Compatibility layers do NOT own (verified by R-3F / R-4D)

| Domain | Owner |
|--------|-------|
| Execution | `RuntimeKernel` |
| Lifecycle | `RuntimeKernel` |
| Routing | `Dispatcher` |
| Backend identity | `BackendRegistry` |
| Runtime truth | `RuntimeKernel.status()` / `health()` |
| Attestation truth | Projection from kernel (R-4C) |

### All compatibility execution paths delegate to frozen architecture

```
Every production execute path:
  â€¦ â†’ resolveEngineQuery() â†’ RuntimeKernel.executeQuery()
      â†’ Dispatcher â†’ BackendRegistry â†’ Backend
```

### Observation paths (no compatibility wrappers remain)

```
collectRuntimeTruth() â†’ RuntimeKernel â†’ projections â†’ UI
```

### Remaining shim risk areas (R-5C targets)

| Risk | Location |
|------|----------|
| 6-level execute indirection | `facade` â†’ `queryEngine` â†’ `getEngine` â†’ transport â†’ `resolveEngineQuery` â†’ kernel |
| Test-only WASM bypass | `wasmTransportCore` â†’ `wasmLoader` â†’ calendarBackend |
| Dead exports | `resolveWasmEngine`, `apiClient`, `engine/index` |
| Misleading docs | Pre-R-3E chain comments in `runtimeEntry`, `wasmMobileRuntime`, `wasmLoader` |

---

## Success Criteria

| Criterion | Status |
|-----------|--------|
| Every compatibility layer identified | âœ“ Part 2 |
| Every wrapper classified | âœ“ Part 3 |
| Every retirement candidate documented | âœ“ Part 6 |
| Permanent Runtime public API proposed | âœ“ Part 5 |
| No implementation changes | âœ“ Audit only |

---

## Roadmap

| Phase | Deliverable |
|-------|-------------|
| **R-5A** | This inventory (complete) |
| **R-5B** | Public Runtime API Design â€” freeze Runtime 1.0 export surface |
| **R-5C** | Wrapper Retirement â€” remove Type C/D items |
| **R-5D** | Canonical Runtime documentation |
| **R-5DÂ½** | Dead Code Certification |
| **R-5E** | Runtime 1.0 Certification |

---

*Audit performed read-only against repository state post-R-4D. No files modified in R-5A.*
