# Runtime 1.0 Certification

**Status:** **CERTIFIED**  
**Version:** Runtime 1.0  
**Certification date:** 2026-07-08  
**Phase:** R-5E — Runtime 1.0 Certification & Publication  
**Repository commit (certification baseline):** `90afd4b36c322662eaf44cf834599616c8dea65a`

---

## Declaration

**Runtime 1.0 is hereby certified as complete.**

The Runtime subsystem is a stable, foundational infrastructure platform within the Orae Aevara architecture. Its public behavior is frozen. Its internal implementation may evolve under the [Runtime Evolution Policy](./RUNTIME_EVOLUTION_POLICY.md).

Runtime is no longer an actively evolving development project. It is **institutionalized infrastructure**.

---

## Certification Scope

This certification confirms that all prior Runtime phases form a coherent, internally consistent platform:

| Phase | Scope | Status |
|-------|-------|--------|
| R-3 | Execution ownership freeze | ✓ Certified (R-3F) |
| R-4 | Observation ownership freeze | ✓ Certified (R-4D) |
| R-5A | Compatibility inventory | ✓ Complete (historical) |
| R-5B | Public API design | ✓ Frozen — implemented |
| R-5C | ABI hardening + wrapper retirement | ✓ Complete |
| R-5D | Specification + constitution + glossary | ✓ Complete |
| **R-5E** | **Certification + publication + preservation** | **✓ This document** |

---

## Part 1 — Final Certification Verification

### R-3 Execution Freeze

| Criterion | Result | Evidence |
|-----------|--------|----------|
| `RuntimeKernel` is sole execution authority | ✓ | `RuntimeKernelCore.executeQuery()` |
| Dispatcher owns routing | ✓ | `test_operation_dispatcher.ts` |
| BackendRegistry owns identity | ✓ | `test_backend_registry.ts` |
| Lazy initialization preserved | ✓ | `test_runtime_kernel.ts` |
| Lifecycle coordination (init/shutdown/reset) | ✓ | `test_runtime_kernel.ts` |

**Prior verdict:** R-3F — Certified with accepted technical debt (observation + compatibility, since resolved).

### R-4 Observation Freeze

| Criterion | Result | Evidence |
|-----------|--------|----------|
| Kernel is sole truth producer | ✓ | R-4D certification |
| Observation is passive | ✓ | `RUNTIME_OBSERVATION_PASSIVE_OK` |
| Cold-state semantics preserved | ✓ | `RUNTIME_COLD_STATE_OK` |
| No parallel truth producers in production | ✓ | Attestation, UAEC, TruthProvider migrated |
| Projection layer is pure | ✓ | `test_runtime_truth_projection.ts` |

**Prior verdict:** R-4D — Certified with accepted adjacent observations (diagnostics only).

### R-5 Public ABI Freeze

| Criterion | Result | Evidence |
|-----------|--------|----------|
| R-5B design matches `public.ts` | ✓ | ABI semantics test |
| Compatibility chain retired | ✓ | Freeze readiness audit |
| `RuntimeContractClient` replaces wrappers | ✓ | `facade → RuntimeContractClient → kernel` |
| Tier 2/3 symbols not exported | ✓ | `test_runtime_abi_semantics.ts` |
| Import boundaries enforced | ✓ | `RUNTIME_IMPORT_BOUNDARIES_OK` |

### R-5D Specification

| Criterion | Result | Evidence |
|-----------|--------|----------|
| Specification matches implementation | ✓ | R-5D freeze readiness audit |
| Constitution documents invariants | ✓ | 15 principles |
| Glossary defines canonical vocabulary | ✓ | `RUNTIME_GLOSSARY.md` |
| Semantic guarantees consolidated | ✓ | Specification §12 |

### Invariant Regression Check

| Invariant category | Regressed? |
|--------------------|------------|
| Execution (E1–E3) | No |
| Observation (O1–O3) | No |
| Lifecycle (L1–L3) | No |
| Identity (I1–I2) | No |
| Projection (P1–P2) | No |
| ABI (A1–A3) | No |
| Dependency (D1–D2) | No |
| Compatibility (C1–C2) | No |

### Compatibility Layer Check

No compatibility layer owns Runtime behavior. Retired modules (`core.ts`, `wasmLoader.ts`, `wasmMobileRuntime.ts`, `engineTransport.ts`, `queryEngine`) are absent from the production execution path.

---

## Part 2 — Certification Suite Results

**Executed:** 2026-07-08 · from `AstroApp/`

| Suite | Marker | Result |
|-------|--------|--------|
| `test_runtime_abi_semantics.ts` | `RUNTIME_ABI_SEMANTICS_OK` | ✓ PASS |
| `test_runtime_import_boundaries.ts` | `RUNTIME_IMPORT_BOUNDARIES_OK` | ✓ PASS |
| `test_runtime_kernel.ts` | `RUNTIME_KERNEL_OK` | ✓ PASS |
| `test_runtime_truth_projection.ts` | `RUNTIME_TRUTH_PROJECTION_OK` | ✓ PASS |
| `test_runtime_observation_certification.ts` | `RUNTIME_OBSERVATION_FREEZE_CERTIFICATION_OK` | ✓ PASS |
| `test_operation_dispatcher.ts` | `OPERATION_DISPATCHER_OK` | ✓ PASS |
| `test_backend_registry.ts` | `BACKEND_REGISTRY_OK` | ✓ PASS |

**All seven suites green.**

---

## Part 3 — Canonical Publication

The following documents are **authoritative** as of this certification:

| Document | Role |
|----------|------|
| [RUNTIME_SPECIFICATION.md](./RUNTIME_SPECIFICATION.md) | Architecture reference |
| [RUNTIME_CONSTITUTION.md](./RUNTIME_CONSTITUTION.md) | Immutable principles |
| [RUNTIME_PHILOSOPHY.md](./RUNTIME_PHILOSOPHY.md) | Design rationale |
| [RUNTIME_GLOSSARY.md](./RUNTIME_GLOSSARY.md) | Terminology |
| [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md) | Governance |
| [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md) | Gold master record |
| [RUNTIME_FREEZE_READINESS_AUDIT.md](./RUNTIME_FREEZE_READINESS_AUDIT.md) | R-5D verification record |

Documents under `docs/development/RUNTIME_*.md` are **historical migration records** — not normative architecture references.

---

## Part 4 — Governance Statement

Runtime is **infrastructure**. It is intentionally conservative.

- Architectural stability takes precedence over implementation convenience.
- Internal implementation may evolve while preserving Tier 1 behavior.
- Behavioral changes require architecture review, formal RFC, and Runtime 2.0.
- Runtime is the **reference model** for the [Orae Architecture Freeze Cycle](../development/ARCHITECTURE_FREEZE_CYCLE.md).

---

## Part 5 — Accepted Technical Debt

Runtime 1.0 certification accepts the following **non-blocking** items:

| Item | Classification | Blocks certification? |
|------|----------------|----------------------|
| Stale comments referencing retired modules (`routes.ts`, `calendarBackend.ts`) | Documentation drift | No |
| Diagnostic artifact reads (`RuntimeIdentityScreen`) | Adjacent metadata | No |
| Dev HTTP transport (`devTransport.ts`) | Outside Runtime 1.0 | No |
| `public.ts` full import requires RN context in production | Known constraint | No |
| Node tests use `RuntimeKernelCore` injection | Test harness pattern | No |

No open architectural debt blocks Runtime 1.0.

---

## Verdict

```
╔══════════════════════════════════════════╗
║                                          ║
║         RUNTIME 1.0 — CERTIFIED          ║
║                                          ║
║   Execution freeze    ✓                  ║
║   Observation freeze  ✓                  ║
║   Public ABI freeze   ✓                  ║
║   Specification     ✓                  ║
║   Certification     ✓                  ║
║   Publication       ✓                  ║
║                                          ║
╚══════════════════════════════════════════╝
```

Runtime transitions from development project to **maintained platform**.

---

## Signatures & Authority

| Role | Authority |
|------|-----------|
| Execution freeze | R-3F certification |
| Observation freeze | R-4D certification |
| Public ABI | R-5B design + R-5C implementation |
| Specification | R-5D |
| **Runtime 1.0 certification** | **R-5E (this document)** |

---

*Gold master: [RUNTIME_1_0_SNAPSHOT.md](./RUNTIME_1_0_SNAPSHOT.md)*  
*Evolution: [RUNTIME_EVOLUTION_POLICY.md](./RUNTIME_EVOLUTION_POLICY.md)*  
*Methodology: [ARCHITECTURE_FREEZE_CYCLE.md](../development/ARCHITECTURE_FREEZE_CYCLE.md)*

---

## Part 6 — Runtime Bundle Certification Chain (OBS-3)

**Authority:** Runtime 1.0 Certified (R-5E)  
**Status:** Complete (OBS-3F)

The Runtime Bundle subsystem certifies that execution begins from a **verified, resolved, immutable bundle** — not from ambient discovery.

### Architecture

```
Build
  ↓
Runtime Bundle Distribution (OBS-3C)
  ↓
Shell Bootstrap (OBS-3DE)
  ↓
ResolvedRuntimeBundle
  ↓
Witness Verification (OBS-3DF)
  ↓
Runtime Attestation (OBS-3F)
  ↓
RuntimeKernel → Backend → Substrate
  ↓
CalendarState / CosmicState
```

### OBS-3 phase lineage

| Phase | Scope | Status |
|-------|-------|--------|
| OBS-3B | Runtime artifact specification | ✓ |
| OBS-3C | Runtime bundle distribution | ✓ |
| OBS-3DA | Consumption audit | ✓ |
| OBS-3DB | ResolvedRuntimeBundle contract | ✓ |
| OBS-3DC1 | Calendar bundle injection | ✓ |
| OBS-3DC2 | Cosmology bundle injection | ✓ |
| OBS-3DD | Runtime execution policy | ✓ |
| OBS-3DE | Shell bootstrap integration | ✓ |
| OBS-3DF | Witness verification | ✓ |
| OBS-3E | Offline certification | ✓ |
| **OBS-3F** | **Certification closure & hardening** | **✓** |

### Certification gate

Single command (from `AstroApp/`):

```bash
npm run certify-runtime
```

Poetry wrapper (from repo root):

```bash
poetry run python scripts/certify_runtime.py
```

The gate runs: witness verification (OBS-3DF), offline suites (OBS-3E), determinism vectors, dependency closure, performance baseline, and all Runtime 1.0 regression suites.

Success marker: `CERTIFY_RUNTIME_OK`

### Certification artifact registry

Generated at `dist/runtime_certification/`:

| Artifact | Purpose |
|----------|---------|
| `certification_manifest.json` | Top-level certification record |
| `runtime_bundle_id` | Bundle identity |
| `bundle_manifest.sha256` | Tree witness digest |
| `pyodide_runtime_provenance.json` | Pyodide provenance copy |
| `determinism_vectors/` | Live probe outputs at atomic epoch |
| `dependency_audit.json` | Static closure audit |
| `certification_report.json` | Summary + benchmark |

Frozen reference vectors: `certification_vectors/epoch_631152000/`

### Runtime attestation (bootstrap)

After witness verification, bootstrap records infrastructure-only attestation:

```json
{
  "status": "certified",
  "bundle_id": "...",
  "integrity": "verified",
  "offline": true,
  "deterministic": true
}
```

Access: `getRuntimeAttestation()` (bootstrap infrastructure — not `public.ts`).

### Certified vs development boundary

| | Certified | Development / Testing |
|---|-----------|-------------------------|
| Bundle | Required | Optional |
| Witness verification | Enforce | Warn / skip |
| CDN / jsDelivr | Forbidden | Allowed |
| `/assets/wasm/*` | Forbidden | Allowed |
| `/artifacts/pyodide/*` | Forbidden | Allowed |
| UAEC discovery | Forbidden | Allowed |
| Repo walk / fixtures | Forbidden | Allowed |

Discovery code remains in the codebase — gated by `RuntimeExecutionPolicy`, not removed.

### Performance baseline (reference)

Measured by `npm run certify-runtime` (Node CI, expo bundle):

| Phase | Typical |
|-------|---------|
| Bundle resolution | ~150ms |
| Witness verification | ~310ms |
| Runtime initialization | ~2.8s |
| First cosmology query | ~25ms |
| Total cold start | ~5.2s |

Values recorded in `dist/runtime_certification/certification_report.json` on each gate run.

### Recovery procedures

1. **Witness drift** — Rebind via `RuntimeBundleBuilder.bind_witnesses()` or `assemble_runtime_bundle`
2. **Determinism vector mismatch** — Investigate bundle or engine change; update vectors only after intentional science/ABI review: `npm run certify-runtime -- --update-vectors`
3. **Certification failure** — Run individual suites listed in `AstroApp/tests/certify_runtime.ts` for isolation

### Historical implementation reports

Under `docs/development/`: `OBS_3DC1` through `OBS_3F_IMPLEMENTATION_REPORT.md`
