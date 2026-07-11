# Kernel Runtime Specification (R-series)

**Status:** Tier 1 — Kernel Runtime (R-5E)  
**Version:** Runtime 1.0 (kernel layer)  
**Date:** 2026-07-08  
**Authority (kernel certification):** [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md)

> **Kernel Runtime specification (R-series).**  
> This document describes kernel-level Runtime concepts (ABI, backends, observation ownership).  
> It is **not** the Runtime Bundle architecture authority.  
>  
> **Runtime 1.0 Bundle law:** [README.md](./README.md) · [RUNTIME_1_0_ARCHITECTURE.md](./RUNTIME_1_0_ARCHITECTURE.md)

This document defines **kernel Runtime behavior** — not Bundle layout, witness algorithm, or browser boot. For Bundle architecture see Tier 0. For constitutional principles, see [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md).

---

## Table of Contents

1. [Purpose](#1-purpose)
2. [Runtime Philosophy](#2-runtime-philosophy)
3. [Runtime Layers](#3-runtime-layers)
4. [Execution Model](#4-execution-model)
5. [Observation Model](#5-observation-model)
6. [Lifecycle](#6-lifecycle)
7. [Runtime Public ABI](#7-runtime-public-abi)
8. [Application SDK](#8-application-sdk)
9. [Internal Architecture](#9-internal-architecture)
10. [Backend Model](#10-backend-model)
11. [Dependency Graph](#11-dependency-graph)
12. [Semantic Guarantees](#12-semantic-guarantees)
13. [Architectural Invariants](#13-architectural-invariants)
14. [Stability Contract](#14-stability-contract)
15. [Certification History](#15-certification-history)

---

## 1. Purpose

Runtime is the **infrastructure kernel** of Orae Aevara. It:

- Routes contract operations to execution backends
- Coordinates backend lifecycle
- Produces canonical runtime truth for observers
- Exposes a frozen public ABI for infrastructure consumers

Runtime does **not**:

- Render UI
- Parse contract envelopes for presentation (Application SDK)
- Own scientific computation (backends + substrate)
- Provide dev HTTP transport (dev-only Application SDK)

Runtime sits between **Application** (above) and **Execution Engines** (below).

---

## 2. Runtime Philosophy

### Kernel as operating system

Runtime behaves like a mature OS kernel:

- **One execution authority** — `RuntimeKernel`
- **One truth source** — `status()` + `health()`
- **Strict layering** — no bypass imports
- **Frozen ABI** — behavior is contractual; implementation is replaceable

### Behavior over ownership

The public ABI exposes **what Runtime guarantees**, not **which module owns a cache**. Internal reorganization is legal when Tier 1 semantics are preserved.

### Passive observation

Reading runtime state must never cause initialization. Observation and execution are separate concerns with separate rules.

### Mechanical compatibility is debt

Compatibility wrappers exist only during migration. Runtime 1.0 has **no** compatibility execution chain — application code calls the Application SDK, which calls the kernel.

---

## 3. Runtime Layers

```mermaid
flowchart TB
  subgraph application [Application Layer]
    UI[UI — screens, components]
    SDK[Application SDK — facade, RuntimeContractClient]
  end

  subgraph runtime_public [Runtime Public ABI — Tier 1]
    ABI["@/engine/runtime/public"]
  end

  subgraph runtime_internal [Runtime Internals — Tier 2]
    KERNEL[RuntimeKernel]
    DISP[Dispatcher / routes]
    REG[BackendRegistry]
    TRUTH[Truth / projections]
  end

  subgraph backends [Backends]
    CAL[CalendarBackend — WASM]
    COS[CosmologyBackend — Pyodide]
  end

  subgraph substrate [Substrate — Tier 3]
    WASM[wasmEngineCore]
    PYO[pyodide_bridge]
    ART[resolveEngineArtifacts]
  end

  UI --> SDK
  SDK --> KERNEL
  ABI --> KERNEL
  KERNEL --> DISP
  DISP --> REG
  REG --> CAL
  REG --> COS
  CAL --> WASM
  CAL --> ART
  COS --> PYO
  TRUTH -.-> KERNEL
```

| Layer | Stability | May import from |
|-------|-----------|-----------------|
| UI | Application | Application SDK |
| Application SDK | Evolving | Runtime Public ABI (execution facet) |
| Runtime Public ABI | Frozen Tier 1 | Runtime Internals |
| Runtime Internals | Tier 2 | Backends |
| Backends | Tier 2 | Substrate |
| Substrate | Tier 3 | — |

---

## 4. Execution Model

### Authority

`RuntimeKernel.executeQuery(op, params?)` is the **sole execution entry point** into Runtime.

### Production execution flow

```mermaid
flowchart LR
  UI[UI / calendarApi]
  FACADE[facade.ts]
  CLIENT[RuntimeContractClient]
  KERNEL[RuntimeKernel.executeQuery]
  DISP[Dispatcher]
  REG[BackendRegistry]
  BE[Backend.execute]

  UI --> FACADE --> CLIENT --> KERNEL --> DISP --> REG --> BE
```

**Chain (verified at R-5C):**

```
facade → RuntimeContractClient → RuntimeKernel.executeQuery()
      → Dispatcher → BackendRegistry → Backend → Substrate
```

### Routing

Operations are classified by frozen rules in `routes.ts`:

| Operation pattern | Route |
|-------------------|-------|
| `health` | Synthetic — returns `transportHealthEnvelope()` |
| `cosmology.*`, `state.query` | `cosmology` backend |
| `calendar.*`, `validation.snapshot` | `calendar` backend |
| Unknown operations | `calendar` (compatibility mode A — frozen) |

Routing is stateless. The Dispatcher does not execute — it classifies only.

### Lazy initialization

Backends initialize on **first routed `executeQuery`**, not on observation. The `health` synthetic route does not initialize backends.

### Envelope output

`executeQuery()` returns **raw contract envelope JSON**. Envelope parsing, validation, and error translation for UI are Application SDK responsibilities (`RuntimeContractClient`).

### Dev mode

`EXPO_PUBLIC_RUNTIME_MODE=dev` routes through `devTransport.ts` (HTTP to FastAPI). Dev transport is **outside Runtime 1.0** and never loads in release builds.

---

## 5. Observation Model

### Authority

`RuntimeKernel.status()` and `RuntimeKernel.health()` are the **sole producers of runtime truth**.

### Observation flow

```mermaid
flowchart TB
  KERNEL[RuntimeKernel]
  TRUTH[collectRuntimeTruth]
  PROJ[project* helpers]
  PROV[Providers / attestation / UAEC health projection]
  UI[UI]

  KERNEL -->|status + health| TRUTH
  TRUTH --> PROJ
  PROJ --> PROV --> UI
  KERNEL -.->|direct health read| PROV
```

### Truth collection

`collectRuntimeTruth()` reads `status()` and `health()` from the production kernel singleton. It is the canonical read path for observers.

### Projections

Pure functions translate truth into domain vocabulary:

| Projection | Output |
|------------|--------|
| `projectEngineReady` | UI readiness boolean |
| `projectOracleExecuting` | Oracle readiness boolean |
| `projectCapabilities` | Capability map |
| `projectRuntimeAttestation` | L0–L3 attestation record |
| `projectUaecHealth` | Projection into UAEC-shaped `HealthResponse` (legacy UI shape / format only) |
| `projectContractHealthEnvelope` | Contract health JSON |

Projections **never** initialize, execute, or probe.

### Production consumers

| Consumer | Reads from |
|----------|------------|
| `RuntimeTruthProvider` | `collectRuntimeTruth()` + projections |
| `runtimeAttestation` | `collectRuntimeTruth()` + `projectRuntimeAttestation()` |
| `uaecHealth` | `getRuntimeKernel().health()` + `projectUaecHealth()` |
| `BackendProviderRelease` | Truth-derived `engineReady` |

---

## 6. Lifecycle

### Kernel states

```
uninitialized → initializing → ready
                    ↓
                  failed

ready / failed / initializing → shutdown (via shutdown())
shutdown → uninitialized (via reset())
```

### Kernel API

| Method | Effect |
|--------|--------|
| `status()` | Read structural snapshot — **never mutates** |
| `health()` | Read operational snapshot — **never initializes** |
| `executeQuery()` | Route + execute — **may lazy-init backends** |
| `initialize()` | Eager backend warmup |
| `shutdown()` | Release backends, enter `shutdown` |
| `reset()` | Shutdown + clear lifecycle state |

### Backend states

Each backend reports local state via `status()`:

`uninitialized` → `initializing` → `ready` | `failed`

### Readiness vs health

- **Kernel ready** ≠ all backends ready
- **Engine ready** (UI) = projection of status + health
- Observation of cold runtime reports `uninitialized` without side effects

---

## 7. Runtime Public ABI

### Canonical import

```typescript
import {
  getRuntimeKernel,
  collectRuntimeTruth,
  projectEngineReady,
  type RuntimeStatus,
  type BackendAdapter,
} from "@/engine/runtime/public";
```

**Path:** `AstroApp/src/engine/runtime/public.ts`

### ABI independence

The ABI is defined by **exported symbols and documented semantics** — not directory layout or implementation filenames. Internal modules may be reorganized without affecting consumers.

### Export categories

#### Execution

`getRuntimeKernel`, `createRuntimeKernel`, `RuntimeKernel`, `RuntimeKernelOptions`

#### Observation

`collectRuntimeTruth`, `RuntimeTruthSnapshot`, `collectRuntimeAttestation`

#### Types

`RuntimeState`, `RuntimeStatus`, `RuntimeHealth`, `RuntimeHealthStatus`

#### Projections

`projectRuntimeAttestation`, `projectCapabilities`, `projectEngineReady`, `projectOracleExecuting`, `projectUaecHealth`, `projectContractHealthEnvelope`, `ProjectAttestationOptions`

#### Backend contract (types only)

`BackendAdapter`, `BackendId`, `BackendHealth`, `BackendHealthStatus`, `BackendLocalState`, `BackendStatusSnapshot`, `BackendExecuteRequest`

### Not exported (Tier 2–4)

- `BackendRegistry`, `calendarBackend`, `cosmologyBackend`
- `operationDispatcher`, `resolveBackendForOperation`
- `resetRuntimeKernelForTests`, `RuntimeKernelCore` (test harness)
- All substrate modules

### Node test constraint

Full `public.ts` import requires React Native context (production singleton path). Node certification tests use injectable `RuntimeKernelCore` with mock `BackendRegistry`.

---

## 8. Application SDK

The Application SDK is **not** Runtime 1.0 ABI. It provides ergonomics for UI and adapts envelopes for consumption.

### Modules

| Module | Role | Runtime relationship |
|--------|------|---------------------|
| `facade.ts` | Typed op shortcuts | Dev → `devTransport`; prod → `RuntimeContractClient` |
| `runtimeContractClient.ts` | Envelope shell | Calls `getRuntimeKernel().executeQuery()` |
| `calendarApi.ts` / `cosmicApi.ts` | Feature libs | Import `facade` |
| `devTransport.ts` | Dev HTTP | Outside Runtime 1.0 |

### RuntimeContractClient responsibilities

**Owns:**

- Contract envelope parsing and validation
- Offline guards (`assertOfflineMode`, fetch guard)
- UAEC browser health branch
- Typed convenience methods (`getHealth`, `getCalendar`)

**Does not own:**

- Runtime lifecycle
- Operation routing
- Runtime truth
- Backend management

### Platform module

`platform/runtimeEntry.ts` provides shell detection and artifact policy bootstrap only. It does **not** execute contract operations.

---

## 9. Internal Architecture

### Module map

```
engine/runtime/
  public.ts              ← Tier 1 barrel (sole external entry)
  kernel/
    RuntimeKernelCore.ts ← Kernel class (injectable)
    RuntimeKernel.ts     ← Production singleton
    RuntimeState.ts
    RuntimeStatus.ts
  truth/                 ← collectRuntimeTruth + projections
  dispatcher.ts          ← Routing facade
  routes.ts              ← Frozen routing table
  backendRegistry.ts     ← Production registry wiring
  backendRegistryCore.ts ← Registry class
  backends/
    calendarBackend.ts   ← WASM adapter
    cosmologyBackend.ts  ← Pyodide adapter
    types.ts             ← BackendAdapter contract
  syntheticHealth.ts     ← Health envelope for synthetic route

engine/
  runtimeContractClient.ts ← Application SDK execution shell
  facade.ts                ← Application SDK shortcuts
  devTransport.ts          ← Dev-only (not Runtime)
  attestation/             ← Observer infrastructure
```

### Dispatcher

Stateless routing facade. Delegates classification to `routes.ts`. No backend lookup, no execution.

### Registry

Registers `calendar` and `cosmology` backends. Provides identity and `.get(id)` lookup. Does not route operations.

### Synthetic health

The `health` operation route returns `transportHealthEnvelope()` without touching backends. This preserves pre-R-3D synthetic health semantics.

---

## 10. Backend Model

### BackendAdapter contract

```typescript
interface BackendAdapter {
  readonly id: BackendId;
  initialize(options?): Promise<void>;
  execute(request: BackendExecuteRequest): Promise<string>;
  health(): Promise<BackendHealth>;
  status(): BackendStatusSnapshot;
  shutdown(): Promise<void>;
  resetForTests?(): void | Promise<void>;
}
```

### Registered backends

| ID | Substrate | Operations |
|----|-----------|------------|
| `calendar` | WASM (`engine.wasm`) | `calendar.*`, `validation.snapshot`, unknown ops |
| `cosmology` | Pyodide | `cosmology.*`, `state.query` |

### Ownership boundaries

- **Backend** owns local instance cache and substrate calls
- **Registry** owns identity and lookup
- **Kernel** owns lifecycle coordination and execute routing
- **Dispatcher** owns operation classification

---

## 11. Dependency Graph

### Layer import matrix

| Layer | Allowed imports | Forbidden imports |
|-------|-----------------|-------------------|
| **UI** (`screens/`, `components/`, `lib/`) | Application SDK (`facade`, `calendarApi`) | `runtime/kernel`, `dispatcher`, `backends/*`, `wasmEngineCore`, `resolveEngineArtifacts` |
| **Application SDK** | Runtime kernel execution facet, `devTransport` (dev only) | Direct backend imports, substrate |
| **Providers** (`context/`, `attestation/`) | `@/engine/runtime/public` | Dispatcher, registry internals, backends |
| **Runtime Public ABI** | Runtime internals (re-export only) | Substrate direct |
| **Runtime Internals** | Backends, dispatcher, truth | UI, Application SDK |
| **Backends** | Substrate | UI, Application SDK, public barrel consumers |
| **Substrate** | — | Everything above |

### Enforcement

Static verification: `AstroApp/tests/test_runtime_import_boundaries.ts`

**Documented exceptions:**

- `screens/RuntimeIdentityScreen.tsx` — diagnostic artifact metadata read (adjacent, does not produce truth)
- `components/diagnostics/*` — certification UI (may display truth; must not produce it)

### Retired modules (must not exist)

`core.ts`, `engineTransport.ts`, `wasmMobileRuntime.ts`, `wasmLoader.ts`, `calendar.ts`, `cosmology.ts`, `engine/index.ts`, `apiClient.ts`

---

## 12. Semantic Guarantees

This section is the **authoritative behavioral contract** for Tier 1 APIs.

### `RuntimeKernel.status()`

| Guarantee | Description |
|-----------|-------------|
| ✓ Synchronous | Returns immediately |
| ✓ Passive | Never initializes runtime or backends |
| ✓ Deterministic | Snapshot at call time |
| ✓ Lifecycle-neutral | No mutation of kernel or backend state |
| ✓ Structural | Reports kernel state + per-backend structural state |

### `RuntimeKernel.health()`

| Guarantee | Description |
|-----------|-------------|
| ✓ Asynchronous | Returns `Promise<RuntimeHealth>` |
| ✓ Passive | Does not execute contract operations |
| ✓ Kernel-derived | Aggregates kernel state + backend `health()` only |
| ✓ No probing | Does not load artifacts or instantiate engines beyond backend contract |
| ✓ Operational | Reports `ok` / `degraded` / `failed` aggregate |

### `RuntimeKernel.executeQuery(op, params?)`

| Guarantee | Description |
|-----------|-------------|
| ✓ Authoritative | Sole execution path to backends |
| ✓ Lazy | Backends init on first routed execute |
| ✓ Routed | Classification via frozen Dispatcher rules |
| ✓ Envelope | Returns raw contract envelope JSON string |
| ✓ Health exception | `health` route is synthetic — no backend init |

### `RuntimeKernel.initialize()` / `shutdown()` / `reset()`

| Method | Guarantee |
|--------|-----------|
| `initialize()` | Eager warmup — explicit lifecycle entry |
| `shutdown()` | Coordinated backend release — idempotent |
| `reset()` | Shutdown + clear — returns to uninitialized |

### `collectRuntimeTruth()`

| Guarantee | Description |
|-----------|-------------|
| ✓ Projection only | Reads `status()` + `health()` |
| ✓ Lifecycle-neutral | Never initializes runtime |
| ✓ Passive | No execute side effects |

### Projection helpers (`project*`)

| Guarantee | Description |
|-----------|-------------|
| ✓ Deterministic | Same inputs → same outputs |
| ✓ Side-effect free | No I/O, no initialization |
| ✓ Pure | No execute, no probe, no lifecycle mutation |

### `collectRuntimeAttestation()`

| Guarantee | Description |
|-----------|-------------|
| ✓ Observer only | Composes truth + projection |
| ✓ No WASM probe | Does not call `loadWasmEngine` or `callWasmEngine` |
| ✓ Schema stable | `orae-runtime-attestation/v1` |

---

## 13. Architectural Invariants

These are **constitutional laws** — not implementation suggestions. See also [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md).

### Execution

| Invariant | Rule |
|-----------|------|
| E1 | `RuntimeKernel` is the sole execution authority |
| E2 | All execution passes through `executeQuery()` |
| E3 | All routing passes through Dispatcher + frozen `routes.ts` |

### Observation

| Invariant | Rule |
|-----------|------|
| O1 | `RuntimeKernel` is the sole producer of runtime truth |
| O2 | Observation never initializes runtime |
| O3 | Projections never produce independent truth |

### Lifecycle

| Invariant | Rule |
|-----------|------|
| L1 | Lazy init on execute only — not on observe |
| L2 | `status()` is always safe to call cold |
| L3 | Kernel ready ≠ all backends ready |

### Identity

| Invariant | Rule |
|-----------|------|
| I1 | `BackendRegistry` owns backend identity |
| I2 | Backends are looked up by `BackendId` only |

### Projection

| Invariant | Rule |
|-----------|------|
| P1 | Projection layers are pure |
| P2 | Projection never performs execution |

### ABI

| Invariant | Rule |
|-----------|------|
| A1 | Public ABI exposes behavior, never ownership |
| A2 | ABI is independent of file structure |
| A3 | Tier 1 changes require Runtime 2.0 |

### Dependency

| Invariant | Rule |
|-----------|------|
| D1 | Dependencies flow strictly downward |
| D2 | No layer bypasses its immediate dependency |

### Compatibility

| Invariant | Rule |
|-----------|------|
| C1 | Compatibility layers never own behavior |
| C2 | No compatibility execution chain in Runtime 1.0 |

---

## 14. Stability Contract

### Tier 1 — Public ABI (Runtime 1.x semver)

Compatible across **Runtime 1.x** minor releases. Breaking changes require **Runtime 2.0**.

Includes: all symbols exported from `@/engine/runtime/public` and their documented semantics in §12.

### Tier 2 — Runtime Internals

May change freely if observably equivalent:

- Dispatcher implementation
- Registry wiring strategy
- Backend adapter internals
- `syntheticHealth` implementation
- Module paths within `engine/runtime/`

### Tier 3 — Private Substrate

Never import externally:

- WASM instance caches
- Pyodide singleton
- Artifact resolution caches
- `wasmEngineCore` wire protocol

### Tier 4 — Test Harness

Explicitly unstable:

- `resetRuntimeKernelForTests()`
- `RuntimeKernelCore` with injected registry
- `resetCalendarBackendForTests()` and related hooks

---

## 15. Certification History

| Phase | Document | Verdict | Scope |
|-------|----------|---------|-------|
| R-3F | `docs/development/archive/runtime/R-series/RUNTIME_FREEZE_CERTIFICATION.md` | B — Certified with accepted technical debt | Execution ownership |
| R-4D | `docs/development/archive/runtime/R-series/RUNTIME_OBSERVATION_FREEZE_CERTIFICATION.md` | B — Certified with accepted adjacent observations | Observation ownership |
| R-5B | `docs/development/archive/runtime/R-series/RUNTIME_PUBLIC_API_DESIGN.md` | Frozen design | Public API surface |
| R-5C | `docs/development/archive/runtime/R-series/RUNTIME_ABI_CONTRACT.md` | Complete | ABI hardening + wrapper retirement |
| R-5D | `docs/development/archive/runtime/pre-freeze/RUNTIME_FREEZE_READINESS_AUDIT.md` | **PASS** | Specification readiness |
| **R-5E** | `docs/runtime/RUNTIME_1_0_CERTIFICATION.md` | **CERTIFIED** | **Runtime 1.0 complete** |

### Automated certification suites

Run from `AstroApp/`:

```bash
npx tsx tests/test_runtime_kernel.ts
npx tsx tests/test_operation_dispatcher.ts
npx tsx tests/test_backend_registry.ts
npx tsx tests/test_runtime_truth_projection.ts
npx tsx tests/test_runtime_observation_certification.ts
npx tsx tests/test_runtime_abi_semantics.ts
npx tsx tests/test_runtime_import_boundaries.ts
```

### Migration record (historical — not current architecture)

Phases R-3A through R-5C migrated from inline transport routing to kernel ownership. That history lives in archived R-series records under `docs/development/archive/runtime/R-series/`. **This Kernel Runtime specification supersedes those migration drafts for kernel-layer day-to-day development.** Bundle / boot / witness law is Tier 0 ([README.md](./README.md)).

---

## Related Documents

| Document | Purpose |
|----------|---------|
| [README.md](./README.md) | Runtime documentation entry / authority order |
| [RUNTIME_1_0_ARCHITECTURE.md](./RUNTIME_1_0_ARCHITECTURE.md) | Tier 0 Bundle Runtime architecture (OBS-3G2) |
| [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md) | Kernel principles (5-minute read) |
| [RUNTIME_PHILOSOPHY.md](./RUNTIME_PHILOSOPHY.md) | Kernel design rationale and lessons learned |
| [RUNTIME_GLOSSARY.md](./RUNTIME_GLOSSARY.md) | Kernel terminology |
| [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md) | R-5E kernel certification record |
| [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md) | R-5E kernel gold master time capsule |
| [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md) | Kernel evolution notes |
| [ARCHITECTURE_FREEZE_CYCLE.md](../development/ARCHITECTURE_FREEZE_CYCLE.md) | Orae maturation methodology |
| Archive: R-series | Historical migration records (non-normative) |

---

*Kernel Runtime 1.0 — specified at the ABI/observation layer. Bundle Runtime law is Tier 0.*
