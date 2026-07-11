# Runtime Glossary

**Runtime 1.0** · Kernel vocabulary (R-series)  
**Status:** Tier 1 — Kernel Runtime glossary (R-5E)  
**Scope:** Kernel layer only — not Runtime Bundle law. Bundle authority: [README.md](./README.md).

Terms defined here are authoritative for **Kernel Runtime** documentation. Bundle / boot terminology is governed by Tier 0 ([README.md](./README.md)). When a word appears capitalized in Kernel Runtime docs, it carries the meaning below.

---

## Core Concepts

### Runtime

The infrastructure subsystem that owns **execution**, **lifecycle**, and **canonical truth** for contract operations. Runtime is not the UI, not the Application SDK, and not the scientific engines themselves — it is the coordinator that routes work to backends and reports state.

**Import path (public):** `@/engine/runtime/public`

---

### RuntimeKernel

The frozen execution and observation authority. A single coordinator that:

- Executes contract operations via `executeQuery()`
- Reports structural state via `status()`
- Reports operational condition via `health()`
- Coordinates backend lifecycle (`initialize`, `shutdown`, `reset`)

**Rule:** Nothing else owns execution or runtime truth.

---

### Kernel

Shorthand for **RuntimeKernel** in internal discussion. In documentation, prefer the full term on first use.

---

## Execution & Observation

### Execution

The act of running a contract operation and returning a result. Execution is **authoritative** — it may initialize backends lazily and mutate runtime state. Owned exclusively by `RuntimeKernel.executeQuery()`.

---

### Observation

The act of reading runtime state without executing contract operations. Observation is **passive** — it never initializes runtime. Owned by `status()`, `health()`, and `collectRuntimeTruth()`.

---

### Authority

Ownership of a concern. Runtime recognizes two authorities:

| Concern | Authority |
|---------|-----------|
| Execution | RuntimeKernel |
| Runtime truth | RuntimeKernel |

No other module may claim authority over these concerns.

---

### Truth

Canonical runtime state as produced by the kernel:

| Truth | API | Nature |
|-------|-----|--------|
| Structural truth | `status()` | Synchronous snapshot of kernel + backend lifecycle state |
| Operational truth | `health()` | Asynchronous aggregation of kernel + backend health |

**Rule:** Truth is singular. Everything else is projection.

---

## Translation Layers

### Projection

A **pure function** that translates kernel truth into another vocabulary (attestation levels, UI readiness booleans, UAEC-shaped health responses for legacy consumers, capability maps). Projections never initialize, execute, or probe. “UAEC-shaped” here means a response *format* only — not Runtime architecture and not an assembly-layer claim.

**Examples:** `projectEngineReady()`, `projectRuntimeAttestation()`, `projectUaecHealth()`

---

### Capability

A derived signal indicating what the runtime can do, computed from operational truth. Exposed via `projectCapabilities(health)` — not independently probed.

---

## Backends & Routing

### Backend

An adapter implementing `BackendAdapter` for a specific execution environment:

| Backend ID | Environment |
|------------|-------------|
| `calendar` | WASM (`engine.wasm`) |
| `cosmology` | Pyodide (`pyodide_bridge`) |

Backends own their local caches and substrate wiring. They do not own routing or global lifecycle.

---

### BackendRegistry

The identity and lookup table for registered backends. Owns **which** backends exist — not **how** operations are classified (that is the Dispatcher).

---

### Dispatcher

The routing facade that classifies contract operations and resolves them to a backend or synthetic route (e.g. `health`). Routing rules are frozen in `routes.ts`.

---

### Substrate

Private execution machinery below backends: WASM instantiation, Pyodide bridge, artifact resolution, policy enforcement. Never imported by UI or Application SDK.

---

## Contracts & Wire Format

### Contract

The frozen operation vocabulary (`calendar.now`, `cosmology.live`, etc.) and its versioning (`v1`). Contracts define **what** may be requested — Runtime defines **how** requests are routed and executed.

---

### Envelope

The canonical JSON wire format returned by `executeQuery()`. Contains `status`, `result`, and error fields per contract v1. Parsing and validation for UI consumption belong to the Application SDK.

---

## Lifecycle & State

### Lifecycle

The coordinated state machine of RuntimeKernel and its backends:

```
uninitialized → initializing → ready → shutdown
                     ↓
                   failed
```

Explicit `initialize()` eagerly warms backends. Lazy init occurs on first routed `executeQuery()`.

---

### Status

Structural lifecycle snapshot from `RuntimeKernel.status()`. Includes kernel `state`, per-backend structural state, timestamps, and last error. **Synchronous and passive.**

---

### Health

Operational condition from `RuntimeKernel.health()`. Aggregates kernel state and per-backend health (`ok`, `degraded`, `failed`). **Asynchronous and passive.**

---

### Readiness

A **projected** boolean or level derived from status + health — not an independent measurement. Examples: `projectEngineReady()`, `projectOracleExecuting()`.

---

## API Layers

### ABI (Application Binary Interface)

The frozen **Runtime Public API** exported from `@/engine/runtime/public`. Tier 1 symbols with semver guarantees across Runtime 1.x. Exposes behavior, never implementation ownership.

---

### SDK (Application SDK)

Application-facing convenience layer above Runtime:

| Module | Role |
|--------|------|
| `facade.ts` | Typed shortcuts (`getCalendar`, `apiGet`) |
| `runtimeContractClient.ts` | Envelope parse/validate, offline guards, UAEC-shaped health adaptation (format only) |
| `devTransport.ts` | Dev-only HTTP reference transport (outside Runtime 1.0) |

The SDK calls Runtime; it does not own execution or truth.

---

## Stability Terms

### Tier 1 (Public ABI)

Semver-stable across Runtime 1.x. Breaking changes require Runtime 2.0.

### Tier 2 (Runtime Internals)

Dispatcher, registry, backend implementations — may change freely if observably equivalent.

### Tier 3 (Private Substrate)

WASM caches, Pyodide singletons, artifact resolution — never import externally.

### Tier 4 (Test Harness)

`resetRuntimeKernelForTests`, injectable `RuntimeKernelCore` — explicitly unstable.

---

## Historical Terms (Do Not Use for New Code)

| Retired term | Replaced by |
|--------------|-------------|
| `queryEngine()` | `facade` → `RuntimeContractClient` |
| `getEngine()` | `RuntimeContractClient` |
| `wasmMobileRuntime` | `runtimeContractClient` |
| `wasmLoader` | `calendarBackend` (substrate ownership) |
| `engineTransport` | `RuntimeKernel.executeQuery()` |

---

*Constitution: [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md)*  
*Specification: [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md)*
