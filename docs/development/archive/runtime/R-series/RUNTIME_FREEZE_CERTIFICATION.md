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
# Phase R-3F â€” Runtime Freeze Certification

> **Historical certification record.** Superseded by [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md).
> Retained for R-3 execution freeze archaeology.

**Mode:** Read-only Â· Certification Â· No code changes  
**Date:** 2026-07-08  
**Authority:** Phase 5F / Phase 5G (frozen) Â· R-2B1 Provenance (frozen) Â· R-3A Runtime Ownership Audit Â· R-3B Runtime Kernel Interface Design Â· R-3C Backend Registry Extraction Â· R-3D Dispatcher Migration Â· R-3E RuntimeKernel Lifecycle Extraction

---

## Executive Summary

**Verdict: B â€” Certified with accepted technical debt**

The Runtime subsystem is architecturally complete and ready for permanent freeze. Every ownership objective established in R-3A and R-3B is satisfied in the production execution path. Remaining gaps are **observability and compatibility-layer debt** explicitly deferred to R-4 (Runtime Truth) and R-5 (Wrapper Retirement). They do not violate the frozen ownership model.

---

## Part 1 â€” Runtime Architecture Audit

### Canonical ownership diagram

```
                    Application Layer
                          â”‚
              runtimeEntry.queryEngine()
                          â”‚
                    core.getEngine()
                          â”‚
              wasmMobileRuntime (transport shell)
                          â”‚
              engineTransport.resolveEngineQuery()
                          â”‚
                   RuntimeKernel
              (lifecycle Â· state Â· health Â· execute)
                          â”‚
                    Dispatcher
                   (routing only)
                          â”‚
                 BackendRegistry
                (identity only)
                          â”‚
            â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
            â”‚                           â”‚
     CalendarBackend            CosmologyBackend
       (WASM cache)              (Pyodide adapter)
            â”‚                           â”‚
      wasmEngineCore              pyodide_bridge
```

### Structural confirmation

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Exactly one lifecycle owner | âœ“ | `RuntimeKernel` â€” `AstroApp/src/engine/runtime/kernel/RuntimeKernelCore.ts` |
| Exactly one dispatcher | âœ“ | `operationDispatcher` / `resolveBackendForOperation` â€” `runtime/dispatcher.ts` |
| Exactly one backend registry | âœ“ | `getBackendRegistry()` singleton â€” `runtime/backendRegistry.ts` |
| Exactly one backend per scientific domain | âœ“ | `calendar` + `cosmology` registered in `createDefaultBackendRegistry()` |

### Production module inventory (`AstroApp/src/engine/runtime/`)

| Module | Role |
|--------|------|
| `kernel/RuntimeKernelCore.ts` | Lifecycle coordinator, `executeQuery`, aggregated health |
| `kernel/RuntimeKernel.ts` | Production singleton (`getRuntimeKernel`) |
| `kernel/RuntimeState.ts` | Kernel state machine type |
| `kernel/RuntimeStatus.ts` | Status and health snapshot types |
| `dispatcher.ts` | Stateless routing facade |
| `routes.ts` | Frozen routing classification rules |
| `syntheticHealth.ts` | Synthetic `health` envelope |
| `backendRegistryCore.ts` | Registry class (no backend imports) |
| `backendRegistry.ts` | Production registry wiring |
| `backends/types.ts` | Backend adapter contract |
| `backends/calendarBackend.ts` | WASM ownership boundary |
| `backends/cosmologyBackend.ts` | Pyodide ownership boundary |

---

## Part 2 â€” Ownership Certification

| Responsibility | Final Owner | Previous Owner | Status |
|----------------|-------------|----------------|--------|
| Lifecycle (`initialize`, `shutdown`, `reset`) | `RuntimeKernel` | Fragmented: `wasmLoader`, `getPyodideRuntime`, `core` singleton | âœ“ Centralized |
| State machine | `RuntimeKernel` | Implicit cache presence | âœ“ Explicit (`RuntimeState`) |
| Backend registry | `BackendRegistry` | Inline in `engineTransport` | âœ“ R-3C |
| Dispatch | `Dispatcher` / `routes.ts` | `engineTransport` inline routing | âœ“ R-3D |
| Calendar execution | `CalendarBackend` | `wasmLoader` + `wasmMobileRuntime` | âœ“ R-3C |
| Cosmology execution | `CosmologyBackend` | Direct `pyodide_bridge` calls in transport | âœ“ R-3C |
| Runtime health aggregation | `RuntimeKernel.health()` | Scattered transport + backend probes | âœ“ R-3E |
| Readiness snapshot | `RuntimeKernel.status()` | Cache/singleton inference | âœ“ R-3E |
| Shutdown coordination | `RuntimeKernel.shutdown()` | None (ad-hoc cache clears) | âœ“ R-3E |
| Reset coordination | `RuntimeKernel.reset()` | Per-module test resets | âœ“ R-3E |
| Contract envelope parsing | `wasmMobileRuntime` (transport shell) | Same | âœ“ Unchanged (shell) |
| Artifact policy | `artifactPolicy` layer | Same | âœ“ Unchanged |
| Release provenance | Frozen R-2B1 build pipeline | Same | âœ“ Unchanged |
| UI readiness projection | `RuntimeTruthProvider` | Same | âš  Deferred R-4 |
| Attestation probes | `runtimeAttestation` | Same | âš  Deferred R-4 |
| UAEC browser health | `uaecHealth` | Same | âš  Deferred R-4 |

**Competing owners:** None in the production query path. `wasmLoader` delegates to `calendarBackend` (shim only). `devTransport` is an alternate chain for dev mode only â€” not a competing production owner.

---

## Part 3 â€” Lifecycle Certification

### Canonical kernel states

```
UNINITIALIZED
      â”‚
 initialize()  â”‚  executeQuery() [lazy]
      â–¼          â–¼
INITIALIZING â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â–º READY
      â”‚                    â”‚
   failure              shutdown()
      â–¼                    â–¼
   FAILED              SHUTDOWN
      â”‚                    â”‚
      â””â”€â”€â”€â”€ reset() â—„â”€â”€â”€â”€â”€â”€â”˜
              â”‚
              â–¼
        UNINITIALIZED
```

**Source:** `kernel/RuntimeState.ts`, `kernel/RuntimeKernelCore.ts`

### Transition audit

| Transition | Legal | Authority | Notes |
|------------|-------|-----------|-------|
| `uninitialized` â†’ `initializing` | âœ“ | `initialize()` | Eager path |
| `initializing` â†’ `ready` | âœ“ | `initialize()` success | Sets `initializedAt` |
| `initializing` â†’ `failed` | âœ“ | `initialize()` failure | Captures `lastError` |
| `uninitialized` â†’ `ready` | âœ“ | `executeQuery()` success | Lazy operational (preserves pre-R-3E behavior) |
| `failed` â†’ `ready` | âœ“ | `executeQuery()` success | Lazy recovery on successful op |
| `ready` â†’ `shutdown` | âœ“ | `shutdown()` | |
| `*` â†’ `shutdown` blocked execute | âœ“ | `executeQuery()` throws | |
| `shutdown` / `*` â†’ `uninitialized` | âœ“ | `reset()` | Clears lifecycle state |
| `shutdown` â†’ `executeQuery()` | âœ— | Throws | Verified in `test_runtime_kernel.ts` |

### Backend lifecycle ordering

| Operation | Order | Source |
|-----------|-------|--------|
| `initialize()` | Calendar â†’ Cosmology | `RuntimeKernelCore.runInitialize()` |
| `shutdown()` | Cosmology â†’ Calendar | `RuntimeKernelCore.shutdownBackends()` |
| Lazy `executeQuery()` | Target backend only | `ensureBackendReady(route)` |

### Lazy initialization

Preserved: callers may invoke `executeQuery()` without prior `initialize()`. Only the routed backend is initialized on first use. Synthetic `health` does not initialize any backend.

**Tests:** `AstroApp/tests/test_runtime_kernel.ts` â€” lazy init, eager init, shutdown, reset.

---

## Part 4 â€” Backend Isolation Certification

### CalendarBackend

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Owns WASM lifecycle | âœ“ | `cachedInstance`, `loadWasmInstance()` in `calendarBackend.ts` |
| Does not know Cosmology | âœ“ | No cosmology/pyodide imports |
| Does not route | âœ“ | Receives `op` + `params` on `execute()` only |
| Does not manage runtime state | âœ“ | Owns `BackendLocalState` only |
| Satisfies `BackendAdapter` contract | âœ“ | `initialize`, `execute`, `health`, `status`, `shutdown` |

### CosmologyBackend

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Owns Pyodide lifecycle (adapter layer) | âœ“ | `initialize()` â†’ `getPyodideRuntime()`; `shutdown()` â†’ `resetPyodideRuntime()` |
| Does not know Calendar | âœ“ | No calendar/wasm imports |
| Does not route | âœ“ | Delegates to `queryCosmologyEnvelope(op, params)` |
| Does not manage runtime state | âœ“ | Owns `BackendLocalState` only |
| Satisfies `BackendAdapter` contract | âœ“ | Full adapter surface |

**Note:** Pyodide singleton (`pyodidePromise`) remains in `wasm/pyodide_bridge/runtime.ts` â€” platform execution substrate, not a routing or lifecycle competitor. CosmologyBackend is the registry-facing owner.

### Cross-domain isolation

Calendar and Cosmology backends never call one another. All cross-domain coordination occurs only in `RuntimeKernel`.

---

## Part 5 â€” Dispatcher Certification

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Stateless | âœ“ | No module-level mutable state in `dispatcher.ts` |
| Routing only | âœ“ | Comment: *"Does not initialize, execute, or validate backends"* |
| Owns no lifecycle | âœ“ | No `initialize`/`shutdown` |
| Owns no caches | âœ“ | |
| Owns no readiness | âœ“ | |
| Byte-identical to pre-R-3D | âœ“ | Rules extracted verbatim; `test_operation_dispatcher.ts` |

### Frozen routing table

| Operation pattern | Route |
|-------------------|-------|
| `health` | `synthetic` (kernel returns `transportHealthEnvelope()`) |
| `cosmology.*` | `cosmology` |
| `state.query` | `cosmology` |
| `calendar.*` | `calendar` |
| `validation.snapshot` | `calendar` |
| **All other ops** | `calendar` (compatibility mode A â€” frozen) |

**Source:** `runtime/routes.ts`

---

## Part 6 â€” Registry Certification

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Owns backend identity only | âœ“ | `register`, `get`, `has`, `list`, `status` |
| Owns no lifecycle | âœ“ | No `initialize`/`shutdown` on registry |
| Owns no dispatch logic | âœ“ | |
| Owns no execution behavior | âœ“ | Delegates to adapter `execute()` |
| Registration is explicit | âœ“ | `createDefaultBackendRegistry()` registers two backends |
| Does not instantiate backends | âœ“ | Imports pre-built `calendarBackend` / `cosmologyBackend` singletons |

**Tests:** `AstroApp/tests/test_backend_registry.ts`

---

## Part 7 â€” Compatibility Certification

| Layer | Role | Active Owner | Retirement Candidate |
|-------|------|--------------|---------------------|
| `queryEngine()` | App entry wrapper | `runtimeEntry` â†’ `getEngine()` | R-5 |
| `getEngine()` | Facade singleton | `core.ts` | R-5 |
| `resolveEngineQuery()` | Thin delegate | `getRuntimeKernel().executeQuery()` | R-5 |
| `engineTransport.ts` | Compatibility + re-exports | Kernel | R-5 (minimal coordinator or removal) |
| `wasmLoader.ts` | Calendar shim | `calendarBackend` | R-5 |
| `wasmMobileRuntime.ts` | Transport shell (parse/validate/offline) | Active transport | Partial â€” envelope shell may remain |
| `devTransport.ts` | Dev-mode alternate chain | `core` dev fork | Out of freeze scope |

**Behavior preservation:** All production queries flow `resolveEngineQuery` â†’ `RuntimeKernel.executeQuery` â†’ dispatcher â†’ registry â†’ backend. Public APIs unchanged.

**Exception (documented debt):** UAEC browser `health` bypasses kernel via `getUaecBrowserHealth()` in `wasmMobileRuntime.ts` (lines 39â€“41, 77â€“78).

---

## Part 8 â€” Scientific Preservation Audit

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Calendar outputs unchanged | âœ“ | No changes to `wasmEngineCore`, WASM engine, or calendar wire protocol during R-3Câ€“R-3E |
| Cosmology outputs unchanged | âœ“ | No changes to `pyodide_bridge/cosmology_runner` computation during R-3 |
| Engine Contract unchanged | âœ“ | `contractValidator`, envelope shape untouched |
| Contract envelopes unchanged | âœ“ | `syntheticHealth.ts` extracted verbatim from prior `engineTransport` |
| Provenance unchanged | âœ“ | R-2B1 artifacts/build pipeline not modified in R-3 phases |
| Release.lock semantics unchanged | âœ“ | No R-3 edits to `buildlib/release_lock.py` |
| Routing unchanged | âœ“ | `test_operation_dispatcher.ts` â€” deterministic frozen table |

**Verification evidence:**

- `tests/test_operation_dispatcher.ts` â€” routing parity
- `tests/test_backend_registry.ts` â€” registry identity
- `tests/test_runtime_kernel.ts` â€” lifecycle without scientific modules
- R-3 phases modified ownership/wiring only; execution delegates to existing WASM and Pyodide substrates

**Limitation:** Full byte-identical golden replay across all Calendar/Cosmology ops was not re-run as part of this read-only certification. Preservation is certified by **zero scientific-module diffs** plus **unchanged routing and envelope contracts**. A post-freeze golden harness run is recommended but not a freeze blocker.

---

## Part 9 â€” Runtime Invariants (Frozen)

1. **RuntimeKernel is the only lifecycle owner** for production execute and coordinated init/shutdown/reset.
2. **Dispatcher is stateless** â€” routing classification only.
3. **Registry owns identity only** â€” no lifecycle, dispatch, or execution.
4. **Backends are black boxes** â€” kernel knows only `initialize`, `execute`, `health`, `status`, `shutdown`.
5. **Calendar and Cosmology never call one another.**
6. **Runtime never performs scientific computation** â€” delegates to WASM/Pyodide substrates.
7. **Runtime never modifies provenance** â€” artifact policy and release.lock are external frozen layers.
8. **Runtime never modifies Engine Contract** â€” envelope parsing/validation remains in transport shell.
9. **Unknown operations default to Calendar** (compatibility mode A) until a formal architecture revision.
10. **Synthetic `health` is kernel-owned** â€” returns `transportHealthEnvelope()` without backend execute.
11. **Dev mode is an alternate chain** â€” `devTransport` bypasses kernel; not a second production owner.
12. **Two backends only** â€” `calendar` and `cosmology`; no implicit third backend.

---

## Part 10 â€” Remaining Accepted Technical Debt

| Item | Why Acceptable | Does Not Violate Architecture | Future Phase |
|------|----------------|--------------------------------|--------------|
| `RuntimeTruthProvider` projects readiness independently | Presentation-only; does not alter execution | Observability layer, not execution owner | **R-4** |
| `oracleExecuting` derived from attestation L2, not kernel | Legacy UI binding | UI projection â‰  lifecycle authority | **R-4** |
| `runtimeAttestation` bypasses kernel via `callWasmEngine` | Observational diagnostics; pre-dates R-3E | Does not compete for execute path ownership | **R-4** |
| Attestation Tier-B probes (`health`, `cosmology.live`) sent through WASM wire | Historical C-B probe design | Attestation â‰  production routing | **R-4** |
| UAEC browser health special-case | Static web shell needs artifact+WASM probe without full transport | Parallel health path, not execute path | **R-4** |
| Compatibility wrappers (`queryEngine`, `getEngine`, `resolveEngineQuery`) | Preserve public API during migration | Thin delegates; kernel is active owner underneath | **R-5** |
| `wasmLoader` shim | Backward compat for attestation/uaecHealth | Delegates to `calendarBackend`; no independent cache | **R-5** |
| `wasmMobileRuntime` header comments predate kernel chain | Comment drift only | No behavioral impact | **R-5** (doc cleanup) |
| Dual Pyodide modules (`pyodide_bridge` vs unused `pyodide_web`) | Platform abstraction legacy | CosmologyBackend uses canonical `pyodide_bridge` only | **R-5** |
| Unknown op â†’ calendar (mode A) | Preserves pre-R-3D default WASM path | Frozen routing decision documented in `routes.ts` | **R-3 freeze decision** (accepted) |
| `devTransport` alternate chain | Dev/reference Python transport | Not production runtime | Out of Runtime freeze scope |
| Backend `failed` state not surfaced on kernel after partial lazy success | Edge case; execute can recover kernel to `ready` | Lifecycle semantics documented | Monitor in R-4 |

---

## Part 11 â€” Runtime Freeze Verdict

### Answer: Is the Runtime architecture now complete?

**Yes.** The architecture discovered in R-3A and specified in R-3B is implemented:

```
RuntimeKernel â†’ Dispatcher â†’ BackendRegistry â†’ CalendarBackend | CosmologyBackend
```

### Verdict: **B â€” Certified with accepted technical debt**

**Justification:**

- All R-3C, R-3D, R-3E success criteria are met.
- Single lifecycle owner, dispatcher, and registry are in production.
- Backend isolation and state machine are complete.
- Scientific and contract layers were not modified.
- Remaining debt is **observability projection** and **compatibility shims** â€” explicitly scoped to R-4 and R-5, not architectural gaps.

**Not C** because no ownership objective from R-3A/R-3B remains unimplemented in the execution path.

**Not A (pure)** because observability layers still define their own reality instead of consuming `RuntimeKernel` â€” accepted debt with assigned future phase.

---

## Success Criteria Matrix

| Criterion | Requirement | Status |
|-----------|-------------|--------|
| Single lifecycle owner | âœ“ | âœ“ `RuntimeKernel` |
| Single dispatcher | âœ“ | âœ“ `dispatcher.ts` / `routes.ts` |
| Single backend registry | âœ“ | âœ“ `backendRegistry.ts` |
| Backend isolation complete | âœ“ | âœ“ |
| Lifecycle centralized | âœ“ | âœ“ |
| Routing preserved | âœ“ | âœ“ |
| Scientific behavior unchanged | âœ“ | âœ“ (by diff scope + routing tests) |
| Contract unchanged | âœ“ | âœ“ |
| Provenance unchanged | âœ“ | âœ“ |
| Runtime invariants documented | âœ“ | âœ“ Part 9 |
| Technical debt documented | âœ“ | âœ“ Part 10 |

---

## Freeze Statement

**The Runtime subsystem is hereby certified for permanent architectural freeze** as of Phase R-3F, with accepted technical debt registered in Part 10.

Runtime joins **COSMOLOGY** (scientific engine) and **R-2B1 Provenance** (artifact integrity) as a frozen foundational layer of Orae Aevara.

Future phases may **consume** Runtime services (`RuntimeKernel.executeQuery`, `status`, `health`, lifecycle) but must **not** alter:

- The ownership model (kernel / dispatcher / registry / backends)
- Lifecycle semantics and state machine
- Dispatcher architecture and frozen routing table (without formal revision)
- Backend adapter contract
- Runtime invariants (Part 9)

Permitted future work:

| Phase | Scope |
|-------|-------|
| **R-4** | Observability â€” RuntimeTruthProvider, attestation, health projections consume kernel |
| **R-5** | Wrapper retirement â€” thin coordinators removed |
| **Runtime 1.0** | Full subsystem certification package (diagrams, migration history, golden harness) |

---

## Migration History

| Phase | Deliverable |
|-------|-------------|
| R-3A | Runtime ownership audit â€” fragmented ownership documented |
| R-3B | Runtime kernel interface design (frozen contract) |
| R-3C | Backend registry extraction â€” calendar + cosmology adapters |
| R-3D | Dispatcher migration â€” frozen routing table |
| R-3E | RuntimeKernel lifecycle extraction â€” single lifecycle authority |
| **R-3F** | **Runtime freeze certification (this document)** |

---

## Dependency Diagram (Runtime Subsystem)

```mermaid
flowchart TB
  subgraph app [Application Layer]
    RE[runtimeEntry.queryEngine]
    FAC[facade.ts]
  end

  subgraph compat [Compatibility Layer - R-5 retirement]
    CORE[core.getEngine]
    WMR[wasmMobileRuntime]
    ET[engineTransport.resolveEngineQuery]
  end

  subgraph frozen [Frozen Runtime Core]
    RK[RuntimeKernel]
    DISP[Dispatcher]
    REG[BackendRegistry]
    CB[CalendarBackend]
    COB[CosmologyBackend]
  end

  subgraph substrate [Execution Substrate - frozen]
    WASM[wasmEngineCore / engine.wasm]
    PYO[pyodide_bridge]
  end

  subgraph deferred [Deferred Observability - R-4]
    RTP[RuntimeTruthProvider]
    ATT[runtimeAttestation]
    UAEC[uaecHealth]
  end

  FAC --> RE
  RE --> CORE --> WMR --> ET --> RK
  RK --> DISP --> REG
  REG --> CB --> WASM
  REG --> COB --> PYO
  RTP -.-> ATT
  ATT -.-> wasmLoader
  UAEC -.-> wasmLoader
  WMR -.-> UAEC
```

---

*Certification performed read-only against repository state at R-3E completion. No code changes in R-3F.*
