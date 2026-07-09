# Phase R-5B — Runtime 1.0 Public API Design

> **Historical design record.** Implemented in R-5C. Superseded by canonical documentation:
> [RUNTIME_SPECIFICATION.md](../runtime/RUNTIME_SPECIFICATION.md) ·
> [RUNTIME_1_0_SNAPSHOT.md](../runtime/RUNTIME_1_0_SNAPSHOT.md) (public API inventory)

**Mode:** Architectural design only · No code changes · No refactoring · No deletions  
**Date:** 2026-07-08  
**Status:** **Frozen interface contract** for Runtime 1.0  
**Authority:** R-2B1 Provenance (frozen) · R-3 Runtime Execution (frozen) · R-4 Runtime Observation (frozen) · R-5A Compatibility Inventory (complete)

---

## Executive Summary

Runtime 1.0 exposes **one public surface** — a small, stable ABI. Everything else is implementation.

After R-5C migration, engineers outside `AstroApp/src/engine/runtime/` should import **only** the symbols defined in this document (via the canonical barrel path designed below). They must not depend on dispatcher, registry, backends, transport shims, or loader modules.

**Two APIs exist at the application level:**

| API | Audience | Stability |
|-----|----------|-----------|
| **Runtime 1.0 API** | Infrastructure, providers, certification | Frozen — this document |
| **Application SDK** | React UI, screens, feature libs | Evolves independently atop Runtime |

---

## Part 1 — Runtime 1.0 Public Surface

### Canonical import path (design — not yet implemented)

```
@/engine/runtime/public
```

R-5C will introduce a single barrel re-exporting the symbols below. Until then, paths map to existing modules as noted.

### Category A — Execution

| Symbol | Current path | Semantics |
|--------|--------------|-----------|
| `getRuntimeKernel()` | `runtime/kernel` | Production singleton lifecycle + execute authority |
| `createRuntimeKernel(options?)` | `runtime/kernel` | Construct kernel (tests, tooling) |
| `RuntimeKernel` | `runtime/kernel` | Kernel class |
| `RuntimeKernel.executeQuery(op, params?)` | method | Execute contract op → raw envelope JSON |
| `RuntimeKernel.initialize(options?)` | method | Eager backend lifecycle |
| `RuntimeKernel.shutdown()` | method | Coordinated shutdown |
| `RuntimeKernel.reset()` | method | Coordinated reset |
| `RuntimeKernel.status()` | method | Structural truth (sync) |
| `RuntimeKernel.health()` | method | Operational truth (async) |

**Not public:** `RuntimeKernelCore` (test injection class) — test harness only, see Stability Contract.

### Category B — Observation

| Symbol | Current path | Semantics |
|--------|--------------|-----------|
| `collectRuntimeTruth()` | `runtime/truth` | Read `status()` + `health()` from production kernel |
| `RuntimeTruthSnapshot` | `runtime/truth` | `{ status, health }` pair |

**Recommended public (observer infrastructure):**

| Symbol | Current path | Semantics |
|--------|--------------|-----------|
| `collectRuntimeAttestation()` | `attestation/runtimeAttestation` | Kernel truth → `RuntimeAttestation` record (projection wrapper) |

Observers and certification may call `collectRuntimeAttestation()` or compose `collectRuntimeTruth()` + `projectRuntimeAttestation()` — both are allowed at the **Providers** layer.

### Category C — Types

| Symbol | Current path |
|--------|--------------|
| `RuntimeState` | `runtime/kernel/RuntimeState` |
| `RuntimeStatus` | `runtime/kernel/RuntimeStatus` |
| `RuntimeHealth` | `runtime/kernel/RuntimeStatus` |
| `RuntimeHealthStatus` | `runtime/kernel/RuntimeStatus` |
| `RuntimeKernelOptions` | `runtime/kernel` |

### Category D — Projection helpers (pure — no side effects)

| Symbol | Current path | Purpose |
|--------|--------------|---------|
| `projectRuntimeAttestation(status, health, options?)` | `runtime/truth` | L0–L3 attestation record |
| `projectCapabilities(health)` | `runtime/truth` | Capability map from health |
| `projectEngineReady(status, health)` | `runtime/truth` | UI readiness boolean |
| `projectOracleExecuting(status, health)` | `runtime/truth` | Oracle readiness boolean |
| `projectUaecHealth(health)` | `runtime/truth` | UAEC `HealthResponse` vocabulary |
| `projectContractHealthEnvelope(health)` | `runtime/truth` | Contract health JSON vocabulary |
| `ProjectAttestationOptions` | `runtime/truth` | Attestation projection options |

Projections are **deterministic translators**. They never initialize, execute, or probe.

### Category E — Backend contract types (identity only)

| Symbol | Current path | Purpose |
|--------|--------------|---------|
| `BackendAdapter` | `runtime/backends/types` | Frozen adapter interface (read-only contract) |
| `BackendId` | `runtime/backends/types` | `"calendar" \| "cosmology"` |
| `BackendHealth` | `runtime/backends/types` | Per-backend health shape |
| `BackendHealthStatus` | `runtime/backends/types` | `ok \| degraded \| failed` |
| `BackendLocalState` | `runtime/backends/types` | Backend lifecycle state |
| `BackendStatusSnapshot` | `runtime/backends/types` | Backend status snapshot |
| `BackendExecuteRequest` | `runtime/backends/types` | Execute request shape |

**Not public:** `calendarBackend`, `cosmologyBackend` singletons, `BackendRegistry` class, registry singleton getters.

### Category F — Test harness (explicit non-stable)

| Symbol | Purpose | Stability |
|--------|---------|-----------|
| `resetRuntimeKernelForTests()` | Clear kernel singleton | Test-only; not Runtime 1.0 ABI |
| `RuntimeKernelCore` | Injectable kernel without RN imports | Test-only |

Documented separately so R-5C does not accidentally export these as stable.

### Complete Runtime 1.0 public symbol list (frozen)

```
// Execution
getRuntimeKernel, createRuntimeKernel, RuntimeKernel, RuntimeKernelOptions

// Observation
collectRuntimeTruth, RuntimeTruthSnapshot, collectRuntimeAttestation

// Types
RuntimeState, RuntimeStatus, RuntimeHealth, RuntimeHealthStatus

// Projections
projectRuntimeAttestation, projectCapabilities, projectEngineReady,
projectOracleExecuting, projectUaecHealth, projectContractHealthEnvelope,
ProjectAttestationOptions

// Backend contract types
BackendAdapter, BackendId, BackendHealth, BackendHealthStatus,
BackendLocalState, BackendStatusSnapshot, BackendExecuteRequest
```

**Everything not listed is internal.**

---

## Part 2 — Runtime Internal Surface

The following are **implementation details**. They may change in any minor release without semver obligation to external Runtime consumers.

### Frozen architecture (internal — do not import externally)

| Module / symbol | Role |
|-----------------|------|
| `runtime/dispatcher.ts` | Routing facade |
| `runtime/routes.ts` | Frozen routing rules |
| `operationDispatcher` | Stateless dispatcher object |
| `resolveBackendForOperation` | Route resolution |
| `isCalendarOperation`, `isCosmologyOperation` | Op classification |
| `runtime/backendRegistry.ts` | Production registry wiring |
| `runtime/backendRegistryCore.ts` | Registry class |
| `getBackendRegistry()`, `createDefaultBackendRegistry()` | Registry singleton |
| `runtime/backends/calendarBackend.ts` | WASM backend adapter |
| `runtime/backends/cosmologyBackend.ts` | Pyodide backend adapter |
| `calendarLoadWasmEngine`, `calendarCallWasmEngine` | Backend exports (shim targets) |
| `runtime/syntheticHealth.ts` | `transportHealthEnvelope()` |
| `runtime/kernel/RuntimeKernelCore.ts` | Kernel class (test entry) |

### Compatibility shims (internal — scheduled removal R-5C)

| Module | Fate |
|--------|------|
| `engine/engineTransport.ts` | Remove / inline into internal client |
| `engine/wasmLoader.ts` | Remove |
| `engine/wasmEngine.ts` | Internalize debug; remove `resolveWasmEngine` |
| `engine/core.ts` | Remove production singleton; dev fork stays dev-only |
| `engine/calendar.ts`, `cosmology.ts`, `index.ts` | Retire |

### Contract transport shell (internal — real work, not public)

| Module | Role |
|--------|------|
| `engine/wasmMobileRuntime.ts` | Envelope parse/validate, offline guards, UAEC branch |
| `WasmMobileTransport` | Contract transport implementation |
| `engine/responseParse.ts` | Legacy response parsing |
| `engine/offlineGuard.ts`, `offlineGuardCore.ts` | Offline enforcement |
| `engine/uaecHealth.ts` | UAEC shell detection + `getUaecBrowserHealth()` (uses public kernel API internally) |

### Substrate (private — below Runtime boundary)

| Module | Role |
|--------|------|
| `engine/wasmEngineCore.ts` | WASM instantiate + wire |
| `engine/resolveEngineArtifacts.ts` | UAEC artifact resolution |
| `engine/policy/artifactPolicy.ts` | Provenance policy (R-2B1 adjacent) |
| `wasm/pyodide_bridge/*` | Pyodide execution substrate |
| `engine/transport/wasmTransportCore.ts` | Node parity tests only |
| `engine/transport/wasmTransportNode.ts` | Node parity tests only |
| `engine/devTransport.ts` | Dev HTTP chain (outside Runtime 1.0) |

### Internal directory layout (target after R-5C)

```
engine/runtime/
  public.ts          ← sole external export barrel (new in R-5C)
  kernel/            ← internal + public re-exports
  truth/             ← internal + public re-exports
  dispatcher/        ← internal
  backends/          ← internal (types exported via public)
  syntheticHealth.ts ← internal
```

---

## Part 3 — Import Rules (Frozen)

### Allowed imports

| Layer | May import from |
|-------|-----------------|
| **UI** (`screens/`, `components/` except diagnostics infrastructure) | Application SDK only |
| **Application SDK** (`facade`, `calendarApi`, `cosmicApi`, future `RuntimeContractClient`) | Runtime Public API + shared contract types |
| **Providers** (`RuntimeTruthProvider`, `BackendProvider*`) | Runtime Public API + Application SDK + certification (adjacent) |
| **Certification / Attestation** | Runtime Public API + policy modules (adjacent) |
| **Runtime Public API** | Runtime internals (within `engine/runtime/`) |
| **Runtime internals** | Backend internals, synthetic health, kernel core |
| **Backend internals** | `wasmEngineCore`, `pyodide_bridge`, `resolveEngineArtifacts` |
| **Tests** | Public API + test harness symbols + `wasmEngineCore` for parity |

### Forbidden imports (enforced by convention in R-5C; ESLint boundary optional in R-5D)

| From | Must NOT import |
|------|-----------------|
| UI | `dispatcher`, `backendRegistry`, `*Backend`, `engineTransport`, `wasmLoader`, `wasmEngineCore`, `resolveEngineArtifacts` |
| Application SDK | `dispatcher`, `backendRegistry`, `*Backend` directly |
| Providers | `wasmLoader`, `callWasmEngine`, `getPyodideRuntime`, `calendarBackend` |
| Any non-Runtime module | `runtime/dispatcher`, `runtime/backendRegistry`, `runtime/backends/calendarBackend`, `runtime/backends/cosmologyBackend` |
| Runtime Public API consumers | Must not reach internals except via `runtime/public` barrel |

### Dependency direction rule

```
UI → App SDK → Runtime Public API → Runtime Internals → Backends → Substrate
```

**No upward imports.** No sideways skips (UI → dispatcher).

---

## Part 4 — Runtime Architecture Boundary

```mermaid
flowchart TB
  subgraph app [Application Layer]
    UI[UI Screens / Components]
    SDK[Application SDK]
    PROV[Providers / Certification]
  end

  subgraph public [Runtime 1.0 Public API — FROZEN ABI]
    RK[getRuntimeKernel / RuntimeKernel]
    TR[collectRuntimeTruth]
    PR[Projection helpers]
    TY[RuntimeStatus / RuntimeHealth types]
  end

  subgraph runtime [Runtime Internals — MAY CHANGE]
    KCORE[RuntimeKernelCore]
    DISP[Dispatcher / routes]
    REG[BackendRegistry]
    CB[CalendarBackend]
    COB[CosmologyBackend]
    SYN[syntheticHealth]
    CTS[Contract Transport Shell]
  end

  subgraph substrate [Private Substrate]
    WASM[wasmEngineCore / engine.wasm]
    PYO[pyodide_bridge]
    ART[resolveEngineArtifacts / artifactPolicy]
  end

  UI --> SDK
  PROV --> public
  SDK --> public
  SDK --> CTS

  public --> runtime
  CTS --> public
  DISP --> REG
  REG --> CB
  REG --> COB
  CB --> WASM
  COB --> PYO
  CB --> ART
  KCORE --> DISP
```

**Boundary line:** Everything above `Runtime 1.0 Public API` is Application. Everything below is implementation. Nothing crosses upward.

---

## Part 5 — Existing Public API Classification

| API | Verdict | Category | Rationale |
|-----|---------|----------|-----------|
| `RuntimeKernel` / `getRuntimeKernel()` | **Keep** | Runtime Public API | Frozen execution + observation authority |
| `createRuntimeKernel()` | **Keep** | Runtime Public API | Factory for tests/tooling |
| `collectRuntimeTruth()` | **Keep** | Runtime Public API | Frozen observation read |
| Projection helpers (`project*`) | **Keep** | Runtime Public API | Pure translators per R-4B |
| `BackendAdapter` types | **Keep** | Runtime Public API | Frozen contract surface |
| `queryEngine()` | **Replace** | App SDK → `RuntimeContractClient` | 6-level indirection; not Runtime ABI |
| `getRuntimeTransport()` | **Retire** | R-5C | Only serves `queryEngine` |
| `getEngine()` | **Retire** | R-5C | Compatibility singleton |
| `resolveEngineQuery()` | **Retire** | R-5C | Pure kernel delegate |
| `engineTransport.ts` | **Retire** | R-5C | Shim + stale re-exports |
| `wasmLoader.ts` | **Retire** | R-5C | Calendar backend shim |
| `resolveWasmEngine()` | **Retire** | R-5C/R-5D½ | Zero callers |
| `facade.ts` | **Keep (transitional)** | App SDK | Re-implement atop `RuntimeContractClient`; stable app ergonomics |
| `facadeDev.ts` | **Keep** | Dev SDK | Out of Runtime 1.0 |
| `calendar.ts` | **Retire** | R-5C | Orphan; superseded by `facade` |
| `cosmology.ts` | **Retire** | R-5C | Orphan; superseded by `facade` |
| `engine/index.ts` | **Retire** | R-5C | Dead barrel |
| `apiClient.ts` | **Retire** | R-5D½ | Zero importers |
| `wasmMobileQueryRaw` | **Retire** | R-5D½ | Zero callers |
| `createWasmMobileEngine()` | **Internalize** | Runtime internal | Becomes implementation of `RuntimeContractClient` |
| `WasmMobileTransport` | **Internalize** | Runtime internal | Contract shell — real work, not public |
| `getUaecBrowserHealth()` | **Keep (internal module)** | Invoked by contract shell; uses public `kernel.health()` |
| `collectRuntimeAttestation()` | **Keep** | Runtime Public API (observer) | Thin projection wrapper |
| `platform/runtimeEntry` | **Split** | Platform vs App SDK | `detectPlatform`, policy bootstrap → platform; `queryEngine` → retire |
| `devTransport` | **Keep** | Dev SDK | Not Runtime 1.0 |
| `isCosmologyOp` / `isCalendarOp` | **Retire** | R-5C | Use `dispatcher` internally only |
| `resetEngineForTests()` | **Replace** | Test harness | `resetRuntimeKernelForTests()` + contract client reset |

---

## Part 6 — Runtime API vs Application SDK

### Runtime 1.0 API (infrastructure)

**Owns:**

- Execution lifecycle and query dispatch (`RuntimeKernel`)
- Canonical observation (`collectRuntimeTruth`, types)
- Observation projections (pure functions)
- Backend adapter **type contract** (not implementations)

**Does not own:**

- Engine Contract envelope parsing for UI consumption
- React context providers
- Typed op shortcuts (`getCalendar`, `getCosmologyLive`)
- Platform shell detection
- Dev HTTP reference transport

**Consumers:** Providers, certification collectors, internal contract shell, future tooling.

### Application SDK (convenience)

**Owns:**

- Typed contract operations for UI (`calendarApi`, `cosmicApi`)
- Ergonomic entry (`facade` — transitional)
- Future **`RuntimeContractClient`** — single app-facing execute + parse surface

**Proposed `RuntimeContractClient` (R-5C — design only):**

```typescript
// Application SDK — NOT Runtime 1.0 ABI
class RuntimeContractClient {
  query<T>(op: string, params?: Record<string, unknown>): Promise<T>;
  getHealth(): Promise<HealthResponse>;
  // Internally: kernel.executeQuery + parseContractEnvelope + validateContractOutput
  //             + offline guards + UAEC branch
}
```

**Relationship:**

```
UI / calendarApi / cosmicApi
        ↓
RuntimeContractClient  (App SDK)
        ↓
RuntimeKernel.executeQuery()  (Runtime Public API)
```

`queryEngine()` today is a **deprecated App SDK path** through obsolete wrappers — not Runtime.

### Platform module (`platform/runtimeEntry`)

| Symbol | Layer |
|--------|-------|
| `detectPlatform()`, `getPlatformBundleConfig()` | Platform (not Runtime) |
| `DISTRIBUTION_RUNTIME` | Platform |
| `setArtifactPolicyMode` bootstrap | Platform + provenance |
| `queryEngine()` | Retire → `RuntimeContractClient` |

---

## Part 7 — Runtime 1.0 Stability Contract

### Tier 1 — Stable Public API (Runtime 1.x semver guarantee)

Compatible across **Runtime 1.x** minor releases. Breaking changes require **Runtime 2.0** and formal architecture revision.

- `RuntimeKernel` method signatures: `executeQuery`, `initialize`, `shutdown`, `reset`, `status`, `health`
- `getRuntimeKernel`, `createRuntimeKernel`
- `collectRuntimeTruth`
- `RuntimeState`, `RuntimeStatus`, `RuntimeHealth`, `RuntimeHealthStatus`
- All `project*` functions and their input/output shapes
- `BackendAdapter` interface and associated types
- `collectRuntimeAttestation` output schema (`orae-runtime-attestation/v1`)

**Semantic guarantees (frozen by R-3/R-4):**

- Lazy execution preserved
- Passive observation preserved
- Kernel ready ≠ all backends ready
- Unknown ops route to calendar (until formal routing revision)

### Tier 2 — Internal Runtime (may change freely)

- Dispatcher, routes, routing table implementation
- Registry wiring and singleton strategy
- Backend adapter implementations
- `syntheticHealth`, `transportHealthEnvelope` implementation
- Contract transport shell (`WasmMobileTransport`)
- Kernel internal state machine implementation details (states remain stable; transition edge cases may be refined if observably equivalent)
- Module file paths within `engine/runtime/`

### Tier 3 — Private implementation (never import externally)

- WASM instance caches
- Pyodide singleton (`pyodidePromise`)
- Artifact resolution caches
- Singleton holders (`defaultKernel`, `engineInstance`, `transportInstance`)
- `wasmLoader`, `engineTransport` (removed in R-5C)
- `wasmEngineCore` wire protocol
- Debug logging helpers

### Tier 4 — Test harness (explicitly unstable)

- `resetRuntimeKernelForTests`
- `RuntimeKernelCore` direct construction in integration tests
- `resetCalendarBackendForTests`, registry test hooks

---

## Part 8 — R-5C Caller Migration Matrix

Mechanical substitution plan. **No migration in R-5B.**

### Execution path

| Current import / call | Future import / call | Notes |
|----------------------|----------------------|-------|
| `queryEngine(op, params)` | `runtimeClient.query(op, params)` | App SDK `RuntimeContractClient` |
| `getEngine().apiGet(op, params)` | `runtimeClient.query(op, params)` | Remove singleton |
| `getEngine().getCalendar()` | `runtimeClient.query("calendar.now")` or `facade.getCalendar()` | Facade reimplemented on client |
| `resolveEngineQuery(op, params)` | `getRuntimeKernel().executeQuery(op, params)` | Internal to contract client only |
| `engineTransport.resolveEngineQuery` | *(delete module)* | — |
| `getEngine()` | `getRuntimeKernel()` + contract client | No public singleton |
| `getRuntimeTransport()` | *(delete)* | — |
| `createWasmMobileEngine()` | Internal factory for `RuntimeContractClient` | Not exported |

### Observation path (already migrated R-4C — verify only)

| Current | Future | Notes |
|---------|--------|-------|
| `RuntimeTruthProvider` attestation probes | `collectRuntimeTruth()` + projections | ✓ Done |
| `getUaecBrowserHealth()` WASM load | `getRuntimeKernel().health()` + `projectUaecHealth` | ✓ Done |
| `oracleExecuting` from attestation L2 | `projectOracleExecuting(status, health)` | ✓ Done |

### Shim retirement

| Current import | Future | Notes |
|----------------|--------|-------|
| `wasmLoader.loadWasmEngine` | *(delete)* — use kernel execute path | Tests → `wasmEngineCore` |
| `wasmLoader.callWasmEngine` | *(delete)* | Tests → `wasmEngineCore` |
| `wasmEngine.resolveWasmEngine` | *(delete)* | Zero callers |
| `calendarLoadWasmEngine` (public) | Make non-exported backend internal | — |
| `isCosmologyOp` from `engineTransport` | Internal `dispatcher` only | — |
| `from "@/engine/index"` | Remove barrel | — |
| `from "@/engine/calendar"` | `from "@/engine/facade"` or contract client | — |
| `from "@/engine/cosmology"` | `from "@/engine/facade"` or contract client | — |
| `apiClient.ts` | *(delete file)* | Zero importers |

### Provider / UI migration

| Current | Future |
|---------|--------|
| `facade.ts` → `queryEngine` | `facade.ts` → `RuntimeContractClient` |
| `calendarApi.ts` → `facade` | Unchanged surface; facade implementation changes |
| `cosmicApi.ts` → `facade` | Unchanged surface |
| `BackendProviderRelease.engineReady` | Already kernel-derived via TruthProvider ✓ |

### Test harness consolidation

| Current | Future |
|---------|--------|
| `resetEngineForTests()` | `resetRuntimeKernelForTests()` + `runtimeClient.resetForTests()` |
| `resetRuntimeTransportForTests()` | *(delete)* |
| `resetWasmEngineCacheForTests()` | `resetCalendarBackendForTests()` (internal test only) |

### New artifact (R-5C implementation task)

| Artifact | Purpose |
|----------|---------|
| `engine/runtime/public.ts` | Single Runtime 1.0 export barrel |
| `engine/runtimeContractClient.ts` (name TBD) | Application SDK execute + envelope shell |
| ESLint `no-restricted-imports` (optional R-5D) | Enforce import rules |

---

## Success Criteria

| Criterion | Status |
|-----------|--------|
| Runtime 1.0 public interface defined | ✓ Part 1 |
| Runtime internal boundary defined | ✓ Part 2 |
| Import rules frozen | ✓ Part 3 |
| Architecture boundary diagram | ✓ Part 4 |
| Every R-5A wrapper classified | ✓ Part 5 |
| Runtime API vs App SDK separated | ✓ Part 6 |
| Stability contract documented | ✓ Part 7 |
| R-5C migration matrix produced | ✓ Part 8 |
| No implementation changes | ✓ Design only |

---

## Freeze Statement

**R-5B freezes the Runtime 1.0 public interface contract.**

After R-5C implementation:

1. External code imports **only** `@/engine/runtime/public` (or documented equivalent).
2. Dispatcher, registry, backends, transport shims, and loaders are **implementation details forever**.
3. Application convenience lives in the **Application SDK**, not in Runtime ABI.
4. Runtime 1.x semver applies to Part 7 Tier 1 symbols only.

This document is the Runtime equivalent of an operating system ABI specification. R-5C performs mechanical caller migration against this contract.

---

## Document lineage

| Phase | Document |
|-------|----------|
| R-5A | `RUNTIME_COMPATIBILITY_INVENTORY.md` |
| **R-5B** | **`RUNTIME_PUBLIC_API_DESIGN.md` (this document)** |
| R-5C | Wrapper retirement (implementation) |
| R-5E | Runtime 1.0 certification |

---

*Architectural design only. No source files modified in R-5B.*
