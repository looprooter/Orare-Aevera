# Orae Architecture Freeze Cycle

**Status:** Governing methodology  
**Established by:** Runtime 1.0 (R-5E, 2026-07-08)  
**Reference implementation:** Runtime subsystem

This document names and formalizes the architectural maturation process that Runtime followed from initial audit through certification and publication. Future foundational subsystems — **Calendar**, **Cosmology**, **Interpretation**, **Provenance**, and others — should mature through this same lifecycle.

Runtime is not merely the first subsystem to be frozen. It is the **reference model** for how infrastructure is engineered across Orae Aevara.

---

## The Cycle

```
┌──────────┐    ┌──────────────┐    ┌────────────┐    ┌───────────────┐
│  Audit   │───▶│  Ownership   │───▶│ Migration  │───▶│ Certification │
│          │    │  Definition  │    │            │    │   (freeze)    │
└──────────┘    └──────────────┘    └────────────┘    └───────┬───────┘
                                                              │
┌──────────┐    ┌──────────────┐    ┌────────────┐    ┌───────▼───────┐
│ Publish  │◀───│ Specification│◀───│ Compat.    │◀───│  Public ABI   │
│ & Certify│    │ & Constitution│   │ Retirement │    │    Design     │
└──────────┘    └──────────────┘    └────────────┘    └───────────────┘
```

### Phase 1 — Audit

**Question:** What exists, who owns what, and where are the contradictions?

Inventory current behavior, parallel authorities, duplicate truth sources, compatibility layers, and import violations. Produce an audit document. No code changes.

**Runtime example:** R-3A Runtime Ownership Audit, R-4A Observability Audit, R-5A Compatibility Inventory

---

### Phase 2 — Ownership Definition

**Question:** Who is the sole authority for each concern?

Define frozen ownership for execution, observation, lifecycle, routing, and truth. Resolve contradictions in design documents before migration.

**Runtime example:** R-3B Runtime Kernel Interface Design, R-4B Truth Ownership Design

---

### Phase 3 — Architectural Migration

**Question:** How do we move production code to match the frozen ownership model?

Implement ownership extraction mechanically. No behavioral discovery. No scope creep. Certification tests guard regressions.

**Runtime example:** R-3C–R-3E (registry, dispatcher, kernel), R-4C (truth consumer migration)

---

### Phase 4 — Certification (Freeze)

**Question:** Is the ownership model correct and complete?

Certify execution or observation freeze with automated tests and a formal verdict document. Accept documented non-blocking debt explicitly.

**Runtime example:** R-3F Execution Freeze Certification, R-4D Observation Freeze Certification

---

### Phase 5 — Public ABI Design

**Question:** What is the stable external surface?

Design Tier 1 exports, semantic guarantees, stability tiers, and consumer migration matrix. Freeze the interface contract before implementation.

**Runtime example:** R-5B Runtime Public API Design

---

### Phase 6 — Compatibility Retirement

**Question:** What shims remain and how do we remove them without changing behavior?

Mechanically retire compatibility wrappers. Shorten execution chains. Harden ABI. Enforce import boundaries.

**Runtime example:** R-5C ABI Hardening + wrapper retirement

---

### Phase 7 — Specification

**Question:** What is this subsystem — not how was it built?

Convert implementation into permanent specification: architecture reference, constitution, glossary, semantic guarantees, diagrams, import boundary rules.

**Runtime example:** R-5D Runtime Specification & Finalization

---

### Phase 8 — Freeze Readiness Audit

**Question:** Does implementation match specification?

Verification only — no discovery. Confirm invariants, ABI, documentation consistency, certification suites.

**Runtime example:** R-5D.8 Freeze Readiness Audit

---

### Phase 9 — Certification & Publication

**Question:** Is this subsystem finished and institutionalized?

Final certification. Promote documentation to canonical status. Establish evolution policy. Record philosophy and gold-master snapshot. Name the methodology for future subsystems.

**Runtime example:** R-5E (this cycle's completion)

---

## Deliverables per Subsystem

When a subsystem completes the freeze cycle, it should produce:

| Deliverable | Purpose |
|-------------|---------|
| `{SUBSYSTEM}_SPECIFICATION.md` | What it is |
| `{SUBSYSTEM}_CONSTITUTION.md` | Immutable principles |
| `{SUBSYSTEM}_PHILOSOPHY.md` | Why it exists |
| `{SUBSYSTEM}_GLOSSARY.md` | Canonical vocabulary |
| `{SUBSYSTEM}_EVOLUTION_POLICY.md` | How it may change |
| `{SUBSYSTEM}_1_0_SNAPSHOT.md` | Gold master time capsule |
| `{SUBSYSTEM}_1_0_CERTIFICATION.md` | Formal certification |
| Certification test suite | Automated invariant enforcement |
| `docs/{subsystem}/README.md` | Canonical index |

Migration documents remain in `docs/development/` as historical records.

---

## Principles of the Cycle

### Freeze ownership before ABI

You cannot define a stable interface until you know who owns each concern. ABI design follows ownership clarification, not the reverse.

### Mechanical migration, not redesign

Migration phases implement frozen designs. Behavioral discovery during migration is a sign the design phase was incomplete.

### Certification is law

If it is not tested, it is not certified. Every invariant worth preserving needs a test or static verification.

### Specification supersedes migration history

Future contributors read the specification, not R-3B. Migration documents are archaeology.

### Publication is explicit

Creating documents is not enough. Certification must declare them canonical and demote migration records to historical status.

### Preservation enables evolution

Evolution policy, gold-master snapshots, and constitutions make 1.x maintenance possible without fear of silent semantic drift.

---

## Applying the Cycle to Future Subsystems

| Subsystem | Candidate concerns to freeze |
|-----------|------------------------------|
| **Calendar** | Artifact replay authority, epoch semantics, contract operation ownership |
| **Cosmology** | Pyodide execution boundary, state query ownership, live computation contract |
| **Interpretation** | Meaning layer vs computation layer, projection vs execution |
| **Provenance** | Artifact policy, release lock, UAEC authority |

Each subsystem should complete Phases 1–9 before being treated as institutionalized infrastructure.

---

## Runtime as Reference

Runtime 1.0 is the first subsystem to complete the Orae Architecture Freeze Cycle. Its documents in `docs/runtime/` are the template.

| Runtime phase | Cycle phase |
|---------------|-------------|
| R-3A | Audit |
| R-3B | Ownership definition |
| R-3C–E | Migration |
| R-3F | Certification |
| R-4A–D | Observation audit → ownership → migration → certification |
| R-5B | Public ABI design |
| R-5C | Compatibility retirement |
| R-5D | Specification + freeze audit |
| R-5E | Certification & publication |

---

## Conclusion

The Architecture Freeze Cycle exists because **foundational subsystems deserve foundational treatment**.

Ad-hoc maturation produces compatibility chains, parallel truth, and documentation that describes migration rather than architecture. The cycle replaces that with a repeatable path from audit to institution.

Runtime proved the cycle works. The next subsystem should follow it deliberately.

---

*Runtime canonical docs: [docs/runtime/README.md](../runtime/README.md)*  
*Runtime certification: [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md)*
