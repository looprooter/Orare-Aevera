# Runtime 1.0 Documentation Index

**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** FROZEN · Release Certificate: PASS  
**Runtime Version:** 1.0 · **Architecture Version:** 1.0

This directory is the **single entry point** for Runtime documentation.

There is exactly one authority path for Runtime 1.0 Bundle architecture: **this README**.

---

## Runtime 1.0 Authority Order

### Tier 0 — Runtime 1.0 Governing Law (Bundle / boot / certification)

| Document | Role |
|----------|------|
| [RUNTIME_1_0_FREEZE.md](./RUNTIME_1_0_FREEZE.md) | Freeze declaration — immutable surface |
| [RUNTIME_1_0_ARCHITECTURE.md](./RUNTIME_1_0_ARCHITECTURE.md) | Canonical Bundle / Contract / Witness / Bootstrap / Boot architecture |
| [RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md](./RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md) | Version policy, frozen dirs, no silent resurrection |
| [runtime_release_certificate.md](./runtime_release_certificate.md) | Human-readable birth certificate |
| [runtime_release_certificate.json](./runtime_release_certificate.json) | Machine-readable birth certificate |
| [RUNTIME_1_0_HISTORY.md](./RUNTIME_1_0_HISTORY.md) | Official lineage — read before archives |
| [RUNTIME_1_0_DOCUMENTATION_RULES.md](./RUNTIME_1_0_DOCUMENTATION_RULES.md) | Terminology / provenance rules |

**No other document may claim to be the canonical Runtime Bundle architecture.**

### Tier 1 — Kernel Runtime (R-series)

Kernel ABI, observation ownership, and internal kernel concepts.  
**Not** Runtime Bundle layout / witness / transport / browser-boot law.

| Document | Scope |
|----------|-------|
| [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md) | Kernel Runtime specification (R-series) |
| [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md) | Kernel principles |
| [RUNTIME_PHILOSOPHY.md](./RUNTIME_PHILOSOPHY.md) | Kernel design rationale |
| [RUNTIME_GLOSSARY.md](./RUNTIME_GLOSSARY.md) | Kernel vocabulary |
| [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md) | Kernel evolution notes (Bundle changes still require Runtime 2.0 per Tier 0) |
| [RUNTIME_1_0_CERTIFICATION.md](./RUNTIME_1_0_CERTIFICATION.md) | R-5E kernel certification record |
| [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md) | R-5E kernel snapshot record |

### Tier 2 — Historical Archives

Not authoritative. Preserved for provenance only.

| Archive | Contents |
|---------|----------|
| [`docs/development/archive/runtime/`](../development/archive/runtime/README.md) | Index of all Runtime historical archives |
| [`…/OBS-3G2/`](../development/archive/runtime/OBS-3G2/README.md) | OBS-3G2 construction reports |
| [`…/OBS-3/`](../development/archive/runtime/OBS-3/README.md) | Pre-G2 Observatory Runtime reports |
| [`…/R-series/`](../development/archive/runtime/R-series/README.md) | R-series migration records |
| [`…/pre-freeze/`](../development/archive/runtime/pre-freeze/README.md) | Superseded Bundle format / distribution drafts |

---

## Layers (do not conflate)

| Layer | Meaning |
|-------|---------|
| **Kernel Runtime** | ABI, backends, observation ownership (R-series) |
| **Runtime Bundle / Runtime 1.0 (OBS-3G2)** | Deterministic distribution, contract, witness, transport, bootstrap, browser boot |
| **UAEC** | Calendar **artifact assembly format** consumed by Runtime Bundle generation — **not** Runtime architecture |

```
Calendar Engine
      ↓
UAEC assembly (calendar package members)
      ↓
Runtime Bundle generation
      ↓
Runtime 1.0
      ↓
Application layers
```

---

## Repository narrative

```
COSMOLOGY
    ↓
Runtime 1.0
    ↓
Calendar
    ↓
Oracle
    ↓
Interpretation
    ↓
Application
```

Runtime is foundational infrastructure — not a project under construction.

---

## Documentation hygiene

```bash
poetry run python scripts/runtime_docs_validate.py
```

Not part of Runtime Certification or `build_project`.
