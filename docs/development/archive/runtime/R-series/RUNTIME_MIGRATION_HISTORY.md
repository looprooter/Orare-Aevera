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
# Runtime Migration History â€” Non-Normative Index

**Status:** Historical records only  
**Superseded by:** [docs/runtime/README.md](../runtime/README.md) (canonical)

---

> **Do not use these documents for current architecture decisions.**
>
> The documents listed below record **how** Runtime reached version 1.0. They are valuable archaeology but are **not** authoritative references.
>
> **Start here instead:** [Runtime Specification](../runtime/RUNTIME_SPECIFICATION.md)

---

## Canonical References (Use These)

| Document | Purpose |
|----------|---------|
| [RUNTIME_SPECIFICATION.md](../runtime/RUNTIME_SPECIFICATION.md) | What Runtime is |
| [RUNTIME_CONSTITUTION.md](../runtime/RUNTIME_CONSTITUTION.md) | Immutable principles |
| [RUNTIME_PHILOSOPHY.md](../runtime/RUNTIME_PHILOSOPHY.md) | Design rationale |
| [RUNTIME_GLOSSARY.md](../runtime/RUNTIME_GLOSSARY.md) | Terminology |
| [RUNTIME_EVOLUTION_POLICY.md](../runtime/RUNTIME_EVOLUTION_POLICY.md) | Governance |
| [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md) | Certification |
| [RUNTIME_1_0_SNAPSHOT.md](../runtime/RUNTIME_1_0_SNAPSHOT.md) | Gold master |

---

## Historical Migration Documents

### R-3 â€” Execution

| Document | Phase | Content |
|----------|-------|---------|
| [RUNTIME_FREEZE_CERTIFICATION.md](./RUNTIME_FREEZE_CERTIFICATION.md) | R-3F | Execution freeze certification (pre-observation migration) |

### R-4 â€” Observation

| Document | Phase | Content |
|----------|-------|---------|
| [RUNTIME_OBSERVABILITY_AUDIT.md](./RUNTIME_OBSERVABILITY_AUDIT.md) | R-4A | Parallel truth producer audit |
| [RUNTIME_TRUTH_OWNERSHIP_DESIGN.md](./RUNTIME_TRUTH_OWNERSHIP_DESIGN.md) | R-4B | Truth ownership design (frozen) |
| [RUNTIME_OBSERVATION_FREEZE_CERTIFICATION.md](./RUNTIME_OBSERVATION_FREEZE_CERTIFICATION.md) | R-4D | Observation freeze certification |

### R-5 â€” ABI & Specification

| Document | Phase | Content |
|----------|-------|---------|
| [RUNTIME_COMPATIBILITY_INVENTORY.md](./RUNTIME_COMPATIBILITY_INVENTORY.md) | R-5A | Compatibility layer inventory |
| [RUNTIME_PUBLIC_API_DESIGN.md](./RUNTIME_PUBLIC_API_DESIGN.md) | R-5B | Public API design (implemented in R-5C) |
| [RUNTIME_ABI_CONTRACT.md](./RUNTIME_ABI_CONTRACT.md) | R-5C | Transitional ABI contract (superseded by specification) |

---

## Methodology

| Document | Purpose |
|----------|---------|
| [ARCHITECTURE_FREEZE_CYCLE.md](./ARCHITECTURE_FREEZE_CYCLE.md) | Orae maturation methodology (canonical â€” applies beyond Runtime) |

---

## Phase Timeline

```
R-3  Execution ownership    â†’ kernel, dispatcher, registry
R-4  Observation ownership â†’ truth + projections
R-5A Compatibility audit
R-5B Public API design
R-5C ABI hardening
R-5D Specification
R-5E Certification & publication  â† Runtime 1.0 complete
```

---

*Runtime 1.0 certified 2026-07-08. See [RUNTIME_1_0_CERTIFICATION.md](../runtime/RUNTIME_1_0_CERTIFICATION.md).*
