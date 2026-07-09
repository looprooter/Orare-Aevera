# Runtime 1.0 — Canonical Documentation

**Status:** Authoritative · Runtime 1.0 Certified (R-5E)  
**Certification date:** 2026-07-08

This directory is the **sole normative reference** for the Orae Aevara Runtime subsystem. Future contributors should start here — not in migration-phase documents under `docs/development/`.

---

## Read First

| Order | Document | Purpose |
|-------|----------|---------|
| 1 | [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md) | What Runtime is — architecture, ABI, guarantees |
| 2 | [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md) | Fifteen immutable principles (5-minute read) |
| 3 | [RUNTIME_GLOSSARY.md](./RUNTIME_GLOSSARY.md) | Canonical terminology |

---

## Governance & Philosophy

| Document | Purpose |
|----------|---------|
| [RUNTIME_PHILOSOPHY.md](./RUNTIME_PHILOSOPHY.md) | Why Runtime exists — essay for future contributors |
| [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md) | How Runtime 1.x may evolve; when Runtime 2.0 is required |
| [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md) | Formal certification declaration |

---

## Certification Record

| Document | Purpose |
|----------|---------|
| [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md) | Gold master — immutable architectural time capsule |
| [RUNTIME_FREEZE_READINESS_AUDIT.md](./RUNTIME_FREEZE_READINESS_AUDIT.md) | R-5D freeze readiness verification |

---

## Historical Records (Non-Normative)

Migration and audit documents from phases R-3 through R-5D live in `docs/development/RUNTIME_*.md`. They document **how** Runtime reached 1.0. They do not define current architecture.

See [ARCHITECTURE_FREEZE_CYCLE.md](../development/ARCHITECTURE_FREEZE_CYCLE.md) for the methodology Runtime followed and that future subsystems should follow.

---

## Quick Reference

**Public ABI import:**

```typescript
import { getRuntimeKernel, collectRuntimeTruth } from "@/engine/runtime/public";
```

**Application execution:**

```
facade → RuntimeContractClient → RuntimeKernel.executeQuery()
```

**Observation:**

```
RuntimeKernel.status() + health() → collectRuntimeTruth() → project*() → UI
```
