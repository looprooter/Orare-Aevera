# Runtime Evolution Policy

**Runtime 1.0** · Governance  
**Status:** Tier 1 — Kernel evolution notes (R-series)  
**Scope:** Kernel layer. Bundle / transport / witness / boot changes remain governed by [RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md](./RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md) and require Runtime 2.0 when architectural.  
**Certification date:** 2026-07-08  
**Authority:** [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md)

This document defines how Runtime may change after certification. It transforms Runtime from a completed implementation into a **maintained platform**.

---

## 1. Purpose

Runtime 1.0 established **what** Runtime guarantees. This policy establishes **how** Runtime may evolve without breaking those guarantees.

The default posture is **conservative**. Stability is a feature.

---

## 2. Runtime 1.x — Permitted Changes

The following changes are **allowed** in Runtime 1.x minor releases without a major version bump, provided all [Architectural Invariants](./RUNTIME_SPECIFICATION.md#13-architectural-invariants) remain satisfied and Tier 1 semantics are unchanged:

### Implementation improvements

- Bug fixes that restore documented behavior
- Performance optimizations with observably equivalent semantics
- Memory or cache efficiency improvements
- Error message clarity (without changing error taxonomy exposed through Tier 1)

### Internal restructuring

- Dispatcher implementation changes
- Registry wiring and singleton strategy changes
- Backend adapter internal refactors
- Module file moves within `engine/runtime/`
- Substrate improvements (WASM wire, Pyodide loading, artifact resolution)

### Backend evolution

- Calendar backend cache strategy changes
- Cosmology backend Pyodide lifecycle improvements
- Substrate dependency updates

### Documentation

- Clarifications that do not change semantics
- Additional examples and cross-references
- Errata to specification wording (with snapshot errata note)

### Test harness

- Additional certification tests
- Improved mock backends for Node tests

---

## 3. Runtime 1.x — Required Conditions

Every permitted change must satisfy:

| Condition | Verification |
|-----------|--------------|
| Tier 1 ABI symbols unchanged | `public.ts` export set stable |
| Tier 1 semantics unchanged | Certification suites green |
| Architectural invariants satisfied | Constitution + invariant tests |
| Import boundaries preserved | `test_runtime_import_boundaries.ts` |
| No new compatibility ownership | No shim reintroduces behavior |

When in doubt, treat a change as behavioral and escalate to §4.

---

## 4. Behavioral Changes — Runtime 2.0 Required

The following changes require **architecture review**, a **formal RFC**, and a **Runtime 2.0** release:

### Tier 1 ABI changes

- Adding, removing, or renaming public exports
- Changing method signatures on `RuntimeKernel`
- Changing input/output shapes of projection functions
- Changing `BackendAdapter` interface contract

### Semantic changes

- `RuntimeKernel.status()` guarantees
- `RuntimeKernel.health()` guarantees
- `RuntimeKernel.executeQuery()` routing or lazy-init semantics
- `collectRuntimeTruth()` passivity guarantees
- Projection purity guarantees

### Ownership changes

- New execution authority
- New truth producer
- Observation that initializes runtime
- Projection that executes or probes

### Structural changes

- Dependency hierarchy changes (layer bypass)
- New backend identity without RFC
- Routing rule changes in `routes.ts`
- Unknown-operation default route change

### Constitutional changes

Any change that would violate or amend the [Runtime Constitution](./RUNTIME_CONSTITUTION.md) requires Runtime 2.0 and explicit constitutional revision.

---

## 5. RFC Process

### When to write an RFC

Write an RFC when a proposed change:

- Touches Tier 1 ABI or semantics
- Adds a new architectural concern
- Changes routing or truth ownership
- Cannot be verified by existing certification suites alone

### RFC minimum contents

1. **Problem statement** — what cannot be achieved within Runtime 1.x
2. **Proposed change** — exact ABI/semantic delta
3. **Invariant impact** — which constitution principles are affected
4. **Migration plan** — consumer impact and transition path
5. **Certification plan** — new or updated test suites
6. **Version target** — Runtime 2.0 (or explicit constitutional amendment)

### Review

RFCs require architecture review before implementation. Runtime 2.0 implementation must produce:

- Updated specification
- Updated constitution (if principles change)
- New `RUNTIME_2_0_SNAPSHOT.md` (preserving 1.0 snapshot unchanged)
- Full certification suite pass

---

## 6. Runtime Governance

### Runtime is infrastructure

Runtime exists to serve Application and scientific engines — not to absorb application concerns. UI ergonomics, envelope parsing for presentation, and dev HTTP transport remain outside Runtime.

### Stability over convenience

When implementation convenience conflicts with invariant preservation, **invariants win**.

### Internal evolution is encouraged

Runtime 1.x explicitly welcomes internal improvement. The ABI exists precisely so internals can evolve without consumer churn.

### Certification is continuous

Any change to Runtime internals that could affect observability must pass the full certification suite before merge. The seven Runtime certification tests are the minimum gate.

---

## 7. Relationship to Other Subsystems

Runtime 1.0 does not freeze Calendar, Cosmology, Interpretation, or Provenance semantics. Those subsystems have their own lifecycles and may mature through the [Orae Architecture Freeze Cycle](../development/ARCHITECTURE_FREEZE_CYCLE.md).

Runtime provides **execution routing and truth infrastructure** for contract operations. Scientific correctness remains with backends and their substrates.

---

## 8. Errata

Specification errata for Runtime 1.0 are recorded in [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md) § Errata. The snapshot itself remains immutable; errata are additive annotations only.

---

## Quick Decision Tree

```
Does the change alter Tier 1 exports or semantics?
  ├─ Yes → RFC + Runtime 2.0
  └─ No → Do invariants still hold?
           ├─ Yes → Runtime 1.x (run certification suites)
           └─ No → RFC + Runtime 2.0
```

---

*Constitution: [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md)*  
*Specification: [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md)*  
*Certification: [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md)*
