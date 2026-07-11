# Runtime 1.0 — Freeze Declaration

**Authority:** Runtime 1.0 Certified (R-5F)  
**Phase:** OBS-3G2 Phase 6  
**Status:** **FROZEN**  
**Effective:** 2026-07-11

---

## Declaration

# Runtime 1.0 Architecture Frozen

Runtime 1.0 is complete, certified, and immutable infrastructure.

It has been:

- scientifically validated (Calendar + Cosmology packages unchanged under Runtime transport),
- structurally validated (Runtime Bundle Contract),
- witness validated (deterministic Bundle identity),
- browser validated (`PYODIDE_BROWSER_BOOT_OK`),
- launcher validated (parity with RuntimeBootstrap),
- regression protected (Runtime Invariants Suite),
- compatibility retired (single canonical layout).

Runtime 1.0 and Cosmology certification are the two bedrock layers of the project. Applications, Calendar interpretation surfaces, Oracle, UI, and shell packaging may evolve freely **on top of** Runtime 1.0. They must not redefine it.

---

## Immutable surface

After this declaration, **no modifications are permitted** to the following except through a future **Runtime 2.0** effort:

| Surface | Owner modules / artifacts |
|---------|---------------------------|
| Runtime Bundle structure | Canonical members under `dist/runtime_bundle` / staged shell copies |
| Runtime Contract | `buildlib/runtime_bundle_contract.py`, `buildlib/runtime_bundle_validator.py` |
| Witness algorithm | `bind_witnesses` (Python) + `computeBundleManifestWitnessDigest*` (TS) |
| BundleTransport | `AstroApp/src/runtime/bootstrap/BundleTransport.ts` |
| RuntimeBootstrap | `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` |
| Certification pipeline | Assemble → contract → bind → stage → certify → browser boot → artifacts |
| Runtime Bundle Certification API | `RuntimeBundleCertification.ts` / `certifyRuntimeBundleRoot()` |
| Launcher validation | Same API as bootstrap — no parallel verifier |
| Browser boot contract | Official Pyodide `indexURL` cold-boot (`PYODIDE_BROWSER_BOOT_OK`) |
| Runtime Invariants | `AstroApp/tests/runtime_invariants/**` categories and PASS semantics |

---

## Allowed under Runtime 1.0

**Bug fixes** are allowed only when they:

1. Preserve Runtime 1.0 architecture (layout, algorithms, pipelines, contracts).
2. Do not change witness algorithm semantics.
3. Do not change BundleTransport selection or FS↔URL equivalence rules.
4. Do not change certification PASS/FAIL meaning.
5. Leave scientific Calendar / Cosmology package bytes unchanged unless the fix is unrelated to Runtime architecture and is separately scientifically certified.

**Patch-class work** (tooling, docs, CI wiring, non-architectural implementation fixes) is allowed under the Runtime versioning policy.

**Rebuilds** that regenerate Bundle ID / witness digests solely because certified *scientific* or *engine package* bytes changed (outside Runtime architecture) remain valid Runtime 1.0 **instances**. The architecture is frozen; instance digests may change when package membership bytes change for scientific reasons governed elsewhere.

Architectural membership of the Runtime Bundle (which files constitute Runtime 1.0) must not change without Runtime 2.0.

---

## Forbidden without Runtime 2.0

- Reintroducing compatibility aliases (`pyodide.wasm`, extracted `stdlib/`, `wheels/` lock mirrors).
- Adding alternate verifiers or shell-specific certification logic.
- Changing `selectBootstrapTransport()` → `verifyRuntimeBundleIntegrity()` as the sole integrity path.
- Changing witness digest input composition or relative-path ordering rules.
- Weakening Runtime Invariants or removing invariant categories.
- Bypassing contract validation before witness bind.
- CDN / discovery boot paths in certified policy.

---

## Reference documents

| Document | Role |
|----------|------|
| [`README.md`](./README.md) | Sole documentation entry / authority order |
| [`RUNTIME_1_0_ARCHITECTURE.md`](./RUNTIME_1_0_ARCHITECTURE.md) | Canonical Bundle architecture |
| [`RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md`](./RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md) | Version policy + frozen directories |
| [`RUNTIME_1_0_HISTORY.md`](./RUNTIME_1_0_HISTORY.md) | Official lineage |
| [`runtime_release_certificate.md`](./runtime_release_certificate.md) | Runtime 1.0 Release Certificate (human) |
| [`runtime_release_certificate.json`](./runtime_release_certificate.json) | Runtime 1.0 Release Certificate (machine) |
| [`docs/development/archive/runtime/`](../development/archive/runtime/README.md) | Historical construction archives (not law) |

---

## Sign-off

| Field | Value |
|-------|-------|
| Runtime Version | `1.0` |
| Architecture Version | `1.0` |
| Authority | Runtime 1.0 Certified (R-5F) |
| Freeze Phase | OBS-3G2 Phase 6 |
| Status | **FROZEN** |

Any future architectural change is **Runtime 2.0** work.
