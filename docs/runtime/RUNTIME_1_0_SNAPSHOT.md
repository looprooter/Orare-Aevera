# Kernel Runtime Snapshot (R-5E)

**IMMUTABLE GOLD MASTER (kernel layer)** — Do not modify except § Errata  
**Version:** Runtime 1.0 (kernel)  
**Certification date:** 2026-07-08  
**Certified by:** R-5E — Kernel Runtime Certification & Publication  
**Scope:** Tier 1 kernel snapshot — **not** Runtime Bundle law. Bundle authority: [README.md](./README.md). OBS-3G2 birth certificate: [runtime_release_certificate.md](./runtime_release_certificate.md).

This document is the permanent architectural time capsule for the **R-5E kernel** Runtime 1.0 surface. Bundle / boot / witness law is defined by Tier 0 documents, not this snapshot.

---

## Identity

| Field | Value |
|-------|-------|
| **Runtime version** | 1.0 |
| **Contract version** | v1 |
| **Certification date** | 2026-07-08 |
| **Certification status** | **CERTIFIED** |
| **Repository commit** | `90afd4b36c322662eaf44cf834599616c8dea65a` |
| **Certification document** | [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md) |
| **Specification version** | 1.0 (2026-07-08) |
| **Constitution version** | 1.0 — 15 principles |

---

## Certification Suite Markers

Recorded at certification (all PASS):

```
RUNTIME_ABI_SEMANTICS_OK
RUNTIME_IMPORT_BOUNDARIES_OK
RUNTIME_KERNEL_OK
RUNTIME_TRUTH_PROJECTION_OK
RUNTIME_OBSERVATION_FREEZE_CERTIFICATION_OK
  RUNTIME_OBSERVATION_PASSIVE_OK
  RUNTIME_COLD_STATE_OK
  RUNTIME_LAZY_INIT_SEMANTICS_OK
  RUNTIME_BACKEND_SEPARATION_OK
  RUNTIME_ATTESTATION_PROJECTION_OK
OPERATION_DISPATCHER_OK
BACKEND_REGISTRY_OK
```

**Suite locations:** `AstroApp/tests/test_runtime_*.ts`, `test_operation_dispatcher.ts`, `test_backend_registry.ts`

---

## Architecture Diagram

### Layer model

```
┌─────────────────────────────────────────┐
│  UI (screens, components, lib)          │
└──────────────────┬──────────────────────┘
                   ▼
┌─────────────────────────────────────────┐
│  Application SDK                          │
│  facade · RuntimeContractClient         │
│  devTransport (dev only)                │
└──────────────────┬──────────────────────┘
                   ▼
┌─────────────────────────────────────────┐
│  Runtime Public ABI (Tier 1)            │
│  @/engine/runtime/public                │
└──────────────────┬──────────────────────┘
                   ▼
┌─────────────────────────────────────────┐
│  Runtime Internals (Tier 2)             │
│  RuntimeKernel · Dispatcher · Registry  │
│  Truth · Projections                    │
└──────────────────┬──────────────────────┘
                   ▼
┌─────────────────────────────────────────┐
│  Backends                               │
│  CalendarBackend (WASM)                 │
│  CosmologyBackend (Pyodide)             │
└──────────────────┬──────────────────────┘
                   ▼
┌─────────────────────────────────────────┐
│  Substrate (Tier 3)                     │
│  wasmEngineCore · pyodide_bridge        │
│  resolveEngineArtifacts · artifactPolicy│
└─────────────────────────────────────────┘
```

### Execution flow (production)

```
UI → facade → RuntimeContractClient → RuntimeKernel.executeQuery()
  → Dispatcher → BackendRegistry → Backend → Substrate
```

### Observation flow

```
RuntimeKernel.status() + health()
  → collectRuntimeTruth()
  → project*()
  → Providers (RuntimeTruthProvider, attestation, UAEC-shaped health projections)
  → UI
```

---

## Tier Definitions

| Tier | Scope | Stability | Exported |
|------|-------|-----------|----------|
| **1** | Public ABI | Runtime 1.x semver | `@/engine/runtime/public` |
| **2** | Runtime internals | May change if equivalent | No |
| **3** | Private substrate | Never external | No |
| **4** | Test harness | Explicitly unstable | No |

---

## Public API Inventory (Tier 1)

**Import path:** `@/engine/runtime/public`

### Execution

- `getRuntimeKernel`
- `createRuntimeKernel`
- `RuntimeKernel`
- `RuntimeKernelOptions` (type)

### Observation

- `collectRuntimeTruth`
- `RuntimeTruthSnapshot` (type)
- `collectRuntimeAttestation`

### Types

- `RuntimeState`
- `RuntimeStatus`
- `RuntimeHealth`
- `RuntimeHealthStatus`

### Projections

- `projectRuntimeAttestation`
- `projectCapabilities`
- `projectEngineReady`
- `projectOracleExecuting`
- `projectUaecHealth`
- `projectContractHealthEnvelope`
- `ProjectAttestationOptions` (type)

### Backend contract (types only)

- `BackendAdapter`
- `BackendId`
- `BackendHealth`
- `BackendHealthStatus`
- `BackendLocalState`
- `BackendStatusSnapshot`
- `BackendExecuteRequest`

---

## Architectural Invariants (Summary)

| # | Invariant |
|---|-----------|
| E1 | RuntimeKernel is sole execution authority |
| E2 | All execution passes through `executeQuery()` |
| E3 | All routing passes through Dispatcher |
| O1 | RuntimeKernel is sole truth producer |
| O2 | Observation never initializes runtime |
| O3 | Projections never produce independent truth |
| L1 | Lazy init on execute only |
| L2 | `status()` safe on cold runtime |
| L3 | Kernel ready ≠ all backends ready |
| I1 | BackendRegistry owns backend identity |
| P1 | Projections are pure |
| A1 | ABI exposes behavior, not ownership |
| D1 | Dependencies flow downward |
| C1 | No compatibility layer owns behavior |

Full detail: [RUNTIME_SPECIFICATION.md §13](./RUNTIME_SPECIFICATION.md#13-architectural-invariants)

---

## Constitution Reference

15 principles — [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md)

Checksum reference (principle count): **15**

---

## Specification Reference

[RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md) — 15 sections, version 1.0

---

## Evolution Policy Reference

[RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md)

**Runtime 1.x:** internal improvement allowed; Tier 1 semantics frozen.  
**Runtime 2.0:** required for behavioral or ABI changes.

---

## Routing Table (Frozen)

| Operation | Route |
|-----------|-------|
| `health` | Synthetic (`transportHealthEnvelope`) |
| `cosmology.*`, `state.query` | `cosmology` backend |
| `calendar.*`, `validation.snapshot` | `calendar` backend |
| Unknown | `calendar` (compatibility mode A) |

---

## Retired Artifacts (Must Not Return)

| Artifact | Retired in |
|----------|------------|
| `queryEngine()` | R-5C |
| `getRuntimeTransport()` | R-5C |
| `getEngine()` / `core.ts` | R-5C |
| `resolveEngineQuery()` / `engineTransport.ts` | R-5C |
| `wasmMobileRuntime.ts` | R-5C |
| `wasmLoader.ts` | R-5C |
| `calendar.ts`, `cosmology.ts`, `engine/index.ts` | R-5C |
| `apiClient.ts` | R-5C |

---

## Accepted Technical Debt

| Item | Impact |
|------|--------|
| Stale comments in `routes.ts`, `calendarBackend.ts` | None — documentation drift only |
| `RuntimeIdentityScreen` artifact metadata read | Diagnostic adjacent — does not produce truth |
| `devTransport.ts` | Dev-only — outside Runtime 1.0 |
| RN context required for full `public.ts` import | Node tests use `RuntimeKernelCore` injection |

**Open architectural debt blocking 1.0:** None

---

## Kernel Document Set (R-5E)

| Document | Role |
|----------|------|
| `RUNTIME_SPECIFICATION.md` | Kernel architecture |
| `RUNTIME_CONSTITUTION.md` | Kernel principles |
| `RUNTIME_PHILOSOPHY.md` | Kernel rationale |
| `RUNTIME_GLOSSARY.md` | Kernel vocabulary |
| `RUNTIME_EVOLUTION_POLICY.md` | Kernel evolution notes |
| `RUNTIME_1_0_CERTIFICATION.md` | Kernel certification record |
| `RUNTIME_1_0_SNAPSHOT.md` | This document |

**Bundle Runtime Tier 0** (layout, witness, boot, freeze): see [README.md](./README.md).

---

## Migration Phase Record

| Phase | Achievement |
|-------|-------------|
| R-3 | Execution ownership → RuntimeKernel |
| R-4 | Observation ownership → kernel truth + projections |
| R-5A | Compatibility inventory |
| R-5B | Public API design frozen |
| R-5C | ABI implementation + wrapper retirement |
| R-5D | Specification + constitution + glossary |
| R-5E | Certification + publication + preservation |

Historical detail: `docs/development/archive/runtime/R-series/` (non-normative)

---

## Errata

*No errata as of certification date.*

Add entries here only for factual corrections to this snapshot. Do not alter the body above.

| Date | Erratum |
|------|---------|
| — | — |

---

*This snapshot is immutable. Runtime 2.0 will produce `RUNTIME_2_0_SNAPSHOT.md` alongside — never replacing this record.*
