# Runtime Constitution

**Runtime 1.0** · Immutable architectural principles  
**Status:** Tier 1 — Kernel Runtime principles (R-5E)  
**Scope:** Kernel layer only — not Runtime Bundle law. Bundle authority: [README.md](./README.md).

Read this document before changing anything under `AstroApp/src/engine/runtime/`.

---

## The Fifteen Principles

### 1. The Kernel Owns Execution

`RuntimeKernel` is the **sole execution authority**. No other module may route operations to backends, coordinate backend lifecycle for execution, or claim execution ownership.

### 2. The Kernel Owns Truth

`RuntimeKernel.status()` and `RuntimeKernel.health()` are the **sole producers of runtime truth**. No consumer may invent parallel truth sources.

### 3. Observation Is Passive

Observation reads truth. It never initializes runtime, never executes contract operations, and never probes backends beyond their declared `health()` contract.

### 4. Execution Is Authoritative

`RuntimeKernel.executeQuery()` is the only path from application intent to backend execution. Execution may trigger lazy initialization; observation may not.

### 5. Projection Is Pure

Projection functions translate truth into vocabulary. They are deterministic, side-effect free, and never initialize, execute, or probe.

### 6. Routing Is Centralized

All operation routing passes through the **Dispatcher** and frozen `routes.ts` rules. Backends do not self-route; callers do not bypass the dispatcher.

### 7. Identity Belongs to the Registry

**BackendRegistry** owns backend identity and lookup. Backends are registered adapters — not discovered ad hoc by consumers.

### 8. The ABI Exposes Behavior, Never Ownership

The Runtime Public ABI (`@/engine/runtime/public`) exposes **what Runtime does**, not **how it is implemented**. Internal modules, caches, and file layout are not contractual.

### 9. Dependencies Flow Downward

```
UI → Application SDK → Runtime Public ABI → Runtime Internals → Backends → Substrate
```

No layer may bypass the layer immediately below it.

### 10. Runtime Truth Is Singular

There is one structural truth (`status`) and one operational truth (`health`). All UI readiness, attestation, and capability signals are **projections** of this pair.

### 11. Compatibility Layers Never Own Behavior

Shims may delegate; they may not define semantics. Compatibility wrappers are retired — behavior lives in the kernel, projections, or Application SDK shell.

### 12. Lazy Initialization Is Preserved

Backends initialize on first routed `executeQuery`, not on observation. Eager initialization requires explicit `initialize()`.

### 13. Contract Envelopes Are the Wire Format

Execution returns raw contract envelope JSON. Parsing, validation, and UI adaptation belong to the **Application SDK** (`RuntimeContractClient`), not the Runtime ABI.

### 14. Tier 1 Semantics Require Runtime 2.0

Breaking changes to Tier 1 ABI symbols or their documented semantics require a formal **Runtime 2.0** revision — not silent drift.

### 15. The Runtime Is Infrastructure, Not Application

Screens, facades, and dev HTTP transport are application concerns. Runtime provides execution and truth; application provides ergonomics and presentation.

---

## When in Doubt

Ask:

1. Does this change **who owns execution**? → Kernel only.
2. Does this change **who owns truth**? → Kernel only.
3. Does this add a **parallel truth producer**? → Forbidden.
4. Does this **bypass a layer**? → Forbidden.
5. Does this **leak implementation** through the public ABI? → Forbidden.

---

*Full specification: [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md)*  
*Philosophy: [RUNTIME_PHILOSOPHY.md](./RUNTIME_PHILOSOPHY.md)*  
*Evolution: [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md)*  
*Terminology: [RUNTIME_GLOSSARY.md](./RUNTIME_GLOSSARY.md)*
