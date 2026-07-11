# Runtime Philosophy

**Runtime 1.0** · Design rationale  
**Status:** Tier 1 — Kernel Runtime design rationale (R-series)  
**Scope:** Kernel layer only — not Runtime Bundle law. Bundle authority: [README.md](./README.md).  
**Date:** 2026-07-08

This document explains *why* Runtime exists and *why* it is shaped the way it is. It is explanatory, not normative — the [Constitution](./RUNTIME_CONSTITUTION.md) and [Specification](./RUNTIME_SPECIFICATION.md) define what must be true. This document helps future contributors understand the reasoning behind those truths.

Read this when you wonder: *"Why can't I just call the WASM loader from the screen?"*

---

## Why Runtime Exists

Orae Aevara executes contract operations across multiple environments: WASM calendar replay, Pyodide cosmology, mobile shells, desktop Tauri, static web export, and dev HTTP reference servers. Without coordination, each environment invents its own path to execution — and each path accumulates assumptions about lifecycle, health, and readiness that contradict each other.

Runtime exists to be the **single coordinator** for that problem. It is not the calendar. It is not cosmology. It is the infrastructure that decides *which engine runs which operation*, *when engines may start*, and *what the system truthfully reports about its own state*.

Before Runtime matured, execution traveled through six layers of compatibility wrappers before reaching any engine. Observation probed WASM directly to answer questions the execution path had already answered differently. UI components inferred readiness from attestation levels that were not derived from the same truth source as the health endpoint. The system worked — but it worked despite its architecture, not because of it.

Runtime 1.0 ends that era.

---

## Why Execution and Observation Were Separated

Execution and observation answer different questions.

**Execution asks:** *"Run this operation and give me a result."* It is authoritative. It may load engines, allocate caches, and mutate lifecycle state. It has side effects by design.

**Observation asks:** *"What is the state of the system right now?"* It is passive. It must be safe to call on a cold system without accidentally starting one. A health check that initializes the runtime is not a health check — it is a hidden boot sequence.

Conflating these concerns was the central architectural mistake of the pre-R-4 era. Attestation loaded WASM to prove the engine existed. UAEC health instantiated artifacts to report readiness. UI providers inferred execution state from probes that were not the same probes execution used. Each observation path was a partial, eager, incompatible truth.

Separating execution from observation was not pedantry. It was the condition for having **one answer** to *"Is the runtime ready?"*

---

## Why Truth Has One Owner

Duplicated truth becomes architectural debt — not immediately, but inevitably.

When two modules can answer *"Is the engine ready?"* differently, the UI will eventually depend on both. Tests will pass against one and fail against the other. Certification will certify the wrong thing. Developers will fix symptoms in the consumer rather than the producer.

`RuntimeKernel.status()` and `RuntimeKernel.health()` are the sole producers of runtime truth because **singularity is cheaper than reconciliation**. Every other signal — engine ready, oracle executing, attestation levels, UAEC health shape, capability maps — is a **projection**: a deterministic translation of the canonical pair into another vocabulary.

This is not a performance optimization. It is an epistemological commitment. The system admits one structural reality and one operational reality. Everything else is commentary.

The R-4 migration eliminated parallel truth producers in production. That work was unglamorous and mechanical. It was also the difference between a system that can be reasoned about and a system that can only be debugged.

---

## Why Execution Has One Owner

Kernels exist because distributed authority does not scale down — it scales confusion.

When `queryEngine`, `getEngine`, `wasmMobileRuntime`, `engineTransport`, and `resolveEngineQuery` each held a fragment of execution responsibility, no single module could answer: *Who initializes the calendar backend? Who routes cosmology? Who owns shutdown?* Ownership was implicit in call chains rather than explicit in architecture.

`RuntimeKernel` consolidates execution authority because a kernel is the smallest unit that can truthfully coordinate lifecycle across multiple backends. The Dispatcher routes. The Registry identifies. The Backends execute. But the Kernel **owns** the contract between them.

This mirrors operating system design for a reason. User programs do not map virtual memory themselves. They syscall. Application code does not route calendar operations to WASM by importing `wasmEngineCore`. It calls the Application SDK, which calls the kernel.

Multiple execution authorities create race conditions in lifecycle, double-initialization paths, and certification surfaces that grow with every new entry point. One authority creates one certification target.

---

## Why Observation Is Passive

Passive observation is the guarantee that **reading state never changes state**.

This sounds obvious until you implement it. WASM loaders are eager. Artifact resolution is eager. Health endpoints historically wanted to *prove* the engine worked by running it. Every eager probe is a latent initialization path waiting for a UI component to trigger it during render.

Passive observation means:

- `status()` returns immediately from structural state
- `health()` aggregates backend health contracts without executing operations
- `collectRuntimeTruth()` never calls `initialize()`
- Projections never load artifacts

The R-4D certification suite encodes this as testable law. Cold runtime reports `uninitialized`. Observation does not change backend init counts. These are not edge cases — they are the definition of correct behavior.

A system that initializes on observation cannot distinguish *"I checked and it was not ready"* from *"I checked and thereby made it ready."* That distinction matters for certification, for offline guarantees, and for user trust.

---

## Why Projection Exists

Truth production and truth translation are different activities and must not be confused.

The kernel produces truth in kernel vocabulary: lifecycle states, backend health statuses, aggregate operational condition. UI needs different vocabularies: boolean readiness flags, attestation level records, UAEC health response shapes, capability maps for gating screens.

**Projection** is the pure functional layer between them. `projectEngineReady(status, health)` does not *discover* readiness — it *translates* structural and operational truth into a boolean the calendar screen can consume.

Without an explicit projection layer, every consumer invents its own translation logic — and each translation drifts. Attestation computed readiness differently than the truth provider. UAEC health shaped responses differently than contract health. The projection layer makes translation **explicit, testable, and pure**.

Pure functions are not a style preference. They are proof that translation does not smuggle execution or observation side effects.

---

## Why ABI Exists

Implementation changes. Behavior commitments persist.

The Runtime Public ABI exists because consumers should depend on **guarantees**, not **files**. When `wasmLoader` owned the WASM cache, consumers that imported `wasmLoader` owned an implementation detail. When the cache moved to `calendarBackend`, those consumers broke — not because behavior changed, but because ownership moved.

The ABI rule — *expose behavior, never ownership* — means:

- `getRuntimeKernel()` is stable; which file defines the singleton is not
- `BackendAdapter` types are stable; which class implements calendar is not
- `projectEngineReady()` semantics are stable; how health is aggregated internally is not

This is why Tier 1 symbols are few. A small ABI is an ABI that can be kept. A large ABI is a compatibility burden pretending to be convenience.

Runtime 1.x exists to let internals improve while externals remain still.

---

## Why Runtime Is Infrastructure

UI should never know about backends.

Screens render. They react to readiness. They dispatch user intent. They do not know whether calendar runs on WASM, whether cosmology runs on Pyodide, or whether calendar package members were assembled via the UAEC artifact format before Bundle packaging. That knowledge is infrastructure concern — and infrastructure concern leaks into UI become features that cannot be tested, certified, or migrated.

The dependency hierarchy exists to enforce a simple rule: **each layer speaks only to the layer below it**.

```
UI → Application SDK → Runtime Public ABI → Internals → Backends → Substrate
```

When a screen imports `calendarBackend` to "just check if WASM is loaded," it has embedded a lifecycle assumption into presentation code. When a provider calls `loadWasmEngine` to answer a readiness question, it has confused observation with execution.

Runtime is infrastructure because infrastructure can be replaced. Application code that bypasses it cannot be migrated — it can only be rewritten.

---

## Lessons Learned

The Runtime maturation from R-1 through R-5 was not a single redesign. It was a sequence of ownership clarifications, each enabling the next.

### What we eliminated

**Compatibility chains that owned behavior.** Six indirection layers between UI and kernel did not add safety — they obscured the real execution path until no one could certify it.

**Parallel truth producers.** Attestation, UAEC health, and UI providers each invented partial answers to readiness questions. Consolidation to kernel truth was mechanical and essential.

**Observation that initialized runtime.** Every eager health probe was a hidden boot path. Passive observation required migrating consumers, not just documenting intent.

**Implementation leakage through imports.** Consumers bound to `wasmLoader`, `engineTransport`, and `core.ts` were bound to history, not to contracts.

### What we clarified

**Execution authority belongs to the kernel.** Routing belongs to the dispatcher. Identity belongs to the registry. Execution belongs to backends. Each concern has one owner.

**Truth is singular; vocabulary is plural.** One producer, many projections — not many producers pretending to agree.

**ABI is behavior.** Files are not architecture. Exports with documented semantics are.

### What we decided for the long term

**Lazy initialization on execute, never on observe.** This preserves offline semantics and cold-state certification.

**Unknown operations route to calendar (compatibility mode A).** Changing this requires Runtime 2.0 and explicit RFC — it is frozen behavior, not an accident.

**Dev transport is outside Runtime 1.0.** Reference HTTP servers are development tools, not infrastructure contracts.

**Runtime is the reference model** for how Orae Aevara matures foundational subsystems. Calendar, Cosmology, Interpretation, and Provenance should follow the same arc: audit, ownership, migration, certification, ABI, specification, publication.

### What future contributors should remember

The hardest problems were not algorithmic. They were **ownership** problems — who executes, who observes, who translates, who caches, who routes. Once ownership was explicit, implementation was mechanical.

If you are about to add a shortcut that bypasses a layer, you are probably about to create the next R-5A compatibility inventory. Stop. Find the owner. Extend the owner. Project from truth.

---

## Closing

Runtime is not clever. It is **disciplined**.

It does not solve calendar mathematics or cosmology integration. It solves the problem every multi-engine system eventually faces: *how do we execute consistently, observe honestly, and evolve internally without lying to our consumers?*

That discipline is now institutionalized. Treat it as load-bearing.

---

*Normative rules: [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md)*  
*Architecture reference: [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md)*  
*Evolution governance: [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md)*  
*Gold master: [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md)*
