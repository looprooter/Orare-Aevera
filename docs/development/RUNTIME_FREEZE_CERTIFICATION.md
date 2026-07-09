# Phase R-3F — Runtime Freeze Certification

> **Historical certification record.** Superseded by [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md).
> Retained for R-3 execution freeze archaeology.

**Mode:** Read-only · Certification · No code changes  
**Date:** 2026-07-08  
**Authority:** Phase 5F / Phase 5G (frozen) · R-2B1 Provenance (frozen) · R-3A Runtime Ownership Audit · R-3B Runtime Kernel Interface Design · R-3C Backend Registry Extraction · R-3D Dispatcher Migration · R-3E RuntimeKernel Lifecycle Extraction

---

## Executive Summary

**Verdict: B — Certified with accepted technical debt**

The Runtime subsystem is architecturally complete and ready for permanent freeze. Every ownership objective established in R-3A and R-3B is satisfied in the production execution path. Remaining gaps are **observability and compatibility-layer debt** explicitly deferred to R-4 (Runtime Truth) and R-5 (Wrapper Retirement). They do not violate the frozen ownership model.

---

## Part 1 — Runtime Architecture Audit

### Canonical ownership diagram

```
                    Application Layer
                          │
              runtimeEntry.queryEngine()
                          │
                    core.getEngine()
                          │
              wasmMobileRuntime (transport shell)
                          │
              engineTransport.resolveEngineQuery()
                          │
                   RuntimeKernel
              (lifecycle · state · health · execute)
                          │
                    Dispatcher
                   (routing only)
                          │
                 BackendRegistry
                (identity only)
                          │
            ┌─────────────┴─────────────┐
            │                           │
     CalendarBackend            CosmologyBackend
       (WASM cache)              (Pyodide adapter)
            │                           │
      wasmEngineCore              pyodide_bridge
```

### Structural confirmation

| Requirement | Status | Evidence |
|-------------|--------|----------|
| Exactly one lifecycle owner | ✓ | `RuntimeKernel` — `AstroApp/src/engine/runtime/kernel/RuntimeKernelCore.ts` |
| Exactly one dispatcher | ✓ | `operationDispatcher` / `resolveBackendForOperation` — `runtime/dispatcher.ts` |
| Exactly one backend registry | ✓ | `getBackendRegistry()` singleton — `runtime/backendRegistry.ts` |
| Exactly one backend per scientific domain | ✓ | `calendar` + `cosmology` registered in `createDefaultBackendRegistry()` |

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

## Part 2 — Ownership Certification

| Responsibility | Final Owner | Previous Owner | Status |
|----------------|-------------|----------------|--------|
| Lifecycle (`initialize`, `shutdown`, `reset`) | `RuntimeKernel` | Fragmented: `wasmLoader`, `getPyodideRuntime`, `core` singleton | ✓ Centralized |
| State machine | `RuntimeKernel` | Implicit cache presence | ✓ Explicit (`RuntimeState`) |
| Backend registry | `BackendRegistry` | Inline in `engineTransport` | ✓ R-3C |
| Dispatch | `Dispatcher` / `routes.ts` | `engineTransport` inline routing | ✓ R-3D |
| Calendar execution | `CalendarBackend` | `wasmLoader` + `wasmMobileRuntime` | ✓ R-3C |
| Cosmology execution | `CosmologyBackend` | Direct `pyodide_bridge` calls in transport | ✓ R-3C |
| Runtime health aggregation | `RuntimeKernel.health()` | Scattered transport + backend probes | ✓ R-3E |
| Readiness snapshot | `RuntimeKernel.status()` | Cache/singleton inference | ✓ R-3E |
| Shutdown coordination | `RuntimeKernel.shutdown()` | None (ad-hoc cache clears) | ✓ R-3E |
| Reset coordination | `RuntimeKernel.reset()` | Per-module test resets | ✓ R-3E |
| Contract envelope parsing | `wasmMobileRuntime` (transport shell) | Same | ✓ Unchanged (shell) |
| Artifact policy | `artifactPolicy` layer | Same | ✓ Unchanged |
| Release provenance | Frozen R-2B1 build pipeline | Same | ✓ Unchanged |
| UI readiness projection | `RuntimeTruthProvider` | Same | ⚠ Deferred R-4 |
| Attestation probes | `runtimeAttestation` | Same | ⚠ Deferred R-4 |
| UAEC browser health | `uaecHealth` | Same | ⚠ Deferred R-4 |

**Competing owners:** None in the production query path. `wasmLoader` delegates to `calendarBackend` (shim only). `devTransport` is an alternate chain for dev mode only — not a competing production owner.

---

## Part 3 — Lifecycle Certification

### Canonical kernel states

```
UNINITIALIZED
      │
 initialize()  │  executeQuery() [lazy]
      ▼          ▼
INITIALIZING ──────────► READY
      │                    │
   failure              shutdown()
      ▼                    ▼
   FAILED              SHUTDOWN
      │                    │
      └──── reset() ◄──────┘
              │
              ▼
        UNINITIALIZED
```

**Source:** `kernel/RuntimeState.ts`, `kernel/RuntimeKernelCore.ts`

### Transition audit

| Transition | Legal | Authority | Notes |
|------------|-------|-----------|-------|
| `uninitialized` → `initializing` | ✓ | `initialize()` | Eager path |
| `initializing` → `ready` | ✓ | `initialize()` success | Sets `initializedAt` |
| `initializing` → `failed` | ✓ | `initialize()` failure | Captures `lastError` |
| `uninitialized` → `ready` | ✓ | `executeQuery()` success | Lazy operational (preserves pre-R-3E behavior) |
| `failed` → `ready` | ✓ | `executeQuery()` success | Lazy recovery on successful op |
| `ready` → `shutdown` | ✓ | `shutdown()` | |
| `*` → `shutdown` blocked execute | ✓ | `executeQuery()` throws | |
| `shutdown` / `*` → `uninitialized` | ✓ | `reset()` | Clears lifecycle state |
| `shutdown` → `executeQuery()` | ✗ | Throws | Verified in `test_runtime_kernel.ts` |

### Backend lifecycle ordering

| Operation | Order | Source |
|-----------|-------|--------|
| `initialize()` | Calendar → Cosmology | `RuntimeKernelCore.runInitialize()` |
| `shutdown()` | Cosmology → Calendar | `RuntimeKernelCore.shutdownBackends()` |
| Lazy `executeQuery()` | Target backend only | `ensureBackendReady(route)` |

### Lazy initialization

Preserved: callers may invoke `executeQuery()` without prior `initialize()`. Only the routed backend is initialized on first use. Synthetic `health` does not initialize any backend.

**Tests:** `AstroApp/tests/test_runtime_kernel.ts` — lazy init, eager init, shutdown, reset.

---

## Part 4 — Backend Isolation Certification

### CalendarBackend

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Owns WASM lifecycle | ✓ | `cachedInstance`, `loadWasmInstance()` in `calendarBackend.ts` |
| Does not know Cosmology | ✓ | No cosmology/pyodide imports |
| Does not route | ✓ | Receives `op` + `params` on `execute()` only |
| Does not manage runtime state | ✓ | Owns `BackendLocalState` only |
| Satisfies `BackendAdapter` contract | ✓ | `initialize`, `execute`, `health`, `status`, `shutdown` |

### CosmologyBackend

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Owns Pyodide lifecycle (adapter layer) | ✓ | `initialize()` → `getPyodideRuntime()`; `shutdown()` → `resetPyodideRuntime()` |
| Does not know Calendar | ✓ | No calendar/wasm imports |
| Does not route | ✓ | Delegates to `queryCosmologyEnvelope(op, params)` |
| Does not manage runtime state | ✓ | Owns `BackendLocalState` only |
| Satisfies `BackendAdapter` contract | ✓ | Full adapter surface |

**Note:** Pyodide singleton (`pyodidePromise`) remains in `wasm/pyodide_bridge/runtime.ts` — platform execution substrate, not a routing or lifecycle competitor. CosmologyBackend is the registry-facing owner.

### Cross-domain isolation

Calendar and Cosmology backends never call one another. All cross-domain coordination occurs only in `RuntimeKernel`.

---

## Part 5 — Dispatcher Certification

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Stateless | ✓ | No module-level mutable state in `dispatcher.ts` |
| Routing only | ✓ | Comment: *"Does not initialize, execute, or validate backends"* |
| Owns no lifecycle | ✓ | No `initialize`/`shutdown` |
| Owns no caches | ✓ | |
| Owns no readiness | ✓ | |
| Byte-identical to pre-R-3D | ✓ | Rules extracted verbatim; `test_operation_dispatcher.ts` |

### Frozen routing table

| Operation pattern | Route |
|-------------------|-------|
| `health` | `synthetic` (kernel returns `transportHealthEnvelope()`) |
| `cosmology.*` | `cosmology` |
| `state.query` | `cosmology` |
| `calendar.*` | `calendar` |
| `validation.snapshot` | `calendar` |
| **All other ops** | `calendar` (compatibility mode A — frozen) |

**Source:** `runtime/routes.ts`

---

## Part 6 — Registry Certification

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Owns backend identity only | ✓ | `register`, `get`, `has`, `list`, `status` |
| Owns no lifecycle | ✓ | No `initialize`/`shutdown` on registry |
| Owns no dispatch logic | ✓ | |
| Owns no execution behavior | ✓ | Delegates to adapter `execute()` |
| Registration is explicit | ✓ | `createDefaultBackendRegistry()` registers two backends |
| Does not instantiate backends | ✓ | Imports pre-built `calendarBackend` / `cosmologyBackend` singletons |

**Tests:** `AstroApp/tests/test_backend_registry.ts`

---

## Part 7 — Compatibility Certification

| Layer | Role | Active Owner | Retirement Candidate |
|-------|------|--------------|---------------------|
| `queryEngine()` | App entry wrapper | `runtimeEntry` → `getEngine()` | R-5 |
| `getEngine()` | Facade singleton | `core.ts` | R-5 |
| `resolveEngineQuery()` | Thin delegate | `getRuntimeKernel().executeQuery()` | R-5 |
| `engineTransport.ts` | Compatibility + re-exports | Kernel | R-5 (minimal coordinator or removal) |
| `wasmLoader.ts` | Calendar shim | `calendarBackend` | R-5 |
| `wasmMobileRuntime.ts` | Transport shell (parse/validate/offline) | Active transport | Partial — envelope shell may remain |
| `devTransport.ts` | Dev-mode alternate chain | `core` dev fork | Out of freeze scope |

**Behavior preservation:** All production queries flow `resolveEngineQuery` → `RuntimeKernel.executeQuery` → dispatcher → registry → backend. Public APIs unchanged.

**Exception (documented debt):** UAEC browser `health` bypasses kernel via `getUaecBrowserHealth()` in `wasmMobileRuntime.ts` (lines 39–41, 77–78).

---

## Part 8 — Scientific Preservation Audit

| Criterion | Status | Evidence |
|-----------|--------|----------|
| Calendar outputs unchanged | ✓ | No changes to `wasmEngineCore`, WASM engine, or calendar wire protocol during R-3C–R-3E |
| Cosmology outputs unchanged | ✓ | No changes to `pyodide_bridge/cosmology_runner` computation during R-3 |
| Engine Contract unchanged | ✓ | `contractValidator`, envelope shape untouched |
| Contract envelopes unchanged | ✓ | `syntheticHealth.ts` extracted verbatim from prior `engineTransport` |
| Provenance unchanged | ✓ | R-2B1 artifacts/build pipeline not modified in R-3 phases |
| Release.lock semantics unchanged | ✓ | No R-3 edits to `buildlib/release_lock.py` |
| Routing unchanged | ✓ | `test_operation_dispatcher.ts` — deterministic frozen table |

**Verification evidence:**

- `tests/test_operation_dispatcher.ts` — routing parity
- `tests/test_backend_registry.ts` — registry identity
- `tests/test_runtime_kernel.ts` — lifecycle without scientific modules
- R-3 phases modified ownership/wiring only; execution delegates to existing WASM and Pyodide substrates

**Limitation:** Full byte-identical golden replay across all Calendar/Cosmology ops was not re-run as part of this read-only certification. Preservation is certified by **zero scientific-module diffs** plus **unchanged routing and envelope contracts**. A post-freeze golden harness run is recommended but not a freeze blocker.

---

## Part 9 — Runtime Invariants (Frozen)

1. **RuntimeKernel is the only lifecycle owner** for production execute and coordinated init/shutdown/reset.
2. **Dispatcher is stateless** — routing classification only.
3. **Registry owns identity only** — no lifecycle, dispatch, or execution.
4. **Backends are black boxes** — kernel knows only `initialize`, `execute`, `health`, `status`, `shutdown`.
5. **Calendar and Cosmology never call one another.**
6. **Runtime never performs scientific computation** — delegates to WASM/Pyodide substrates.
7. **Runtime never modifies provenance** — artifact policy and release.lock are external frozen layers.
8. **Runtime never modifies Engine Contract** — envelope parsing/validation remains in transport shell.
9. **Unknown operations default to Calendar** (compatibility mode A) until a formal architecture revision.
10. **Synthetic `health` is kernel-owned** — returns `transportHealthEnvelope()` without backend execute.
11. **Dev mode is an alternate chain** — `devTransport` bypasses kernel; not a second production owner.
12. **Two backends only** — `calendar` and `cosmology`; no implicit third backend.

---

## Part 10 — Remaining Accepted Technical Debt

| Item | Why Acceptable | Does Not Violate Architecture | Future Phase |
|------|----------------|--------------------------------|--------------|
| `RuntimeTruthProvider` projects readiness independently | Presentation-only; does not alter execution | Observability layer, not execution owner | **R-4** |
| `oracleExecuting` derived from attestation L2, not kernel | Legacy UI binding | UI projection ≠ lifecycle authority | **R-4** |
| `runtimeAttestation` bypasses kernel via `callWasmEngine` | Observational diagnostics; pre-dates R-3E | Does not compete for execute path ownership | **R-4** |
| Attestation Tier-B probes (`health`, `cosmology.live`) sent through WASM wire | Historical C-B probe design | Attestation ≠ production routing | **R-4** |
| UAEC browser health special-case | Static web shell needs artifact+WASM probe without full transport | Parallel health path, not execute path | **R-4** |
| Compatibility wrappers (`queryEngine`, `getEngine`, `resolveEngineQuery`) | Preserve public API during migration | Thin delegates; kernel is active owner underneath | **R-5** |
| `wasmLoader` shim | Backward compat for attestation/uaecHealth | Delegates to `calendarBackend`; no independent cache | **R-5** |
| `wasmMobileRuntime` header comments predate kernel chain | Comment drift only | No behavioral impact | **R-5** (doc cleanup) |
| Dual Pyodide modules (`pyodide_bridge` vs unused `pyodide_web`) | Platform abstraction legacy | CosmologyBackend uses canonical `pyodide_bridge` only | **R-5** |
| Unknown op → calendar (mode A) | Preserves pre-R-3D default WASM path | Frozen routing decision documented in `routes.ts` | **R-3 freeze decision** (accepted) |
| `devTransport` alternate chain | Dev/reference Python transport | Not production runtime | Out of Runtime freeze scope |
| Backend `failed` state not surfaced on kernel after partial lazy success | Edge case; execute can recover kernel to `ready` | Lifecycle semantics documented | Monitor in R-4 |

---

## Part 11 — Runtime Freeze Verdict

### Answer: Is the Runtime architecture now complete?

**Yes.** The architecture discovered in R-3A and specified in R-3B is implemented:

```
RuntimeKernel → Dispatcher → BackendRegistry → CalendarBackend | CosmologyBackend
```

### Verdict: **B — Certified with accepted technical debt**

**Justification:**

- All R-3C, R-3D, R-3E success criteria are met.
- Single lifecycle owner, dispatcher, and registry are in production.
- Backend isolation and state machine are complete.
- Scientific and contract layers were not modified.
- Remaining debt is **observability projection** and **compatibility shims** — explicitly scoped to R-4 and R-5, not architectural gaps.

**Not C** because no ownership objective from R-3A/R-3B remains unimplemented in the execution path.

**Not A (pure)** because observability layers still define their own reality instead of consuming `RuntimeKernel` — accepted debt with assigned future phase.

---

## Success Criteria Matrix

| Criterion | Requirement | Status |
|-----------|-------------|--------|
| Single lifecycle owner | ✓ | ✓ `RuntimeKernel` |
| Single dispatcher | ✓ | ✓ `dispatcher.ts` / `routes.ts` |
| Single backend registry | ✓ | ✓ `backendRegistry.ts` |
| Backend isolation complete | ✓ | ✓ |
| Lifecycle centralized | ✓ | ✓ |
| Routing preserved | ✓ | ✓ |
| Scientific behavior unchanged | ✓ | ✓ (by diff scope + routing tests) |
| Contract unchanged | ✓ | ✓ |
| Provenance unchanged | ✓ | ✓ |
| Runtime invariants documented | ✓ | ✓ Part 9 |
| Technical debt documented | ✓ | ✓ Part 10 |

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
| **R-4** | Observability — RuntimeTruthProvider, attestation, health projections consume kernel |
| **R-5** | Wrapper retirement — thin coordinators removed |
| **Runtime 1.0** | Full subsystem certification package (diagrams, migration history, golden harness) |

---

## Migration History

| Phase | Deliverable |
|-------|-------------|
| R-3A | Runtime ownership audit — fragmented ownership documented |
| R-3B | Runtime kernel interface design (frozen contract) |
| R-3C | Backend registry extraction — calendar + cosmology adapters |
| R-3D | Dispatcher migration — frozen routing table |
| R-3E | RuntimeKernel lifecycle extraction — single lifecycle authority |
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
