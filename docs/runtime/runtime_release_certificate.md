# Orae Aevara — Runtime 1.0 Release Certificate

**Certificate kind:** Runtime Release Certificate  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Certification level:** Runtime 1.0 Release  
**Certification status:** **PASS**  
**Release date:** 2026-07-11  
**Issued under:** OBS-3G2 Phase 7

This document is the permanent historical certification record (“birth certificate”) for Runtime 1.0.  
Machine-readable companion: [`runtime_release_certificate.json`](./runtime_release_certificate.json).

---

## 1. Runtime Identity

| Field | Value |
|-------|-------|
| Runtime Version | `1.0` |
| Runtime Architecture Version | `1.0` |
| Bundle Version | `1.0` |
| Bundle Schema | `orae-runtime-bundle/v1` |
| Runtime Policy | `certified` (verification mode: `enforce`) |
| SHA Policy | `enforce` |
| Certification Pipeline Version | `orae-runtime-certification-pipeline/v1` |
| Runtime Generation | OBS-3G2 |
| Runtime Authority | Runtime 1.0 Certified (R-5F) |

### Bundle ID

```
33450a6cfdf6465bb30c9b67b575231a771c7ec27359511d1e959f6556a15452
```

### Witness Digest

```
d57924aac8028b74de823532fb9ffaf084a26ba6407e48b91a18843ab5490289
```

Path: `witnesses/bundle_manifest.sha256`

### Package identity anchors (this certified instance)

| Asset | SHA-256 |
|-------|---------|
| Calendar `engine.wasm` | `436328d6c0ac543f2e60ec5338e1ff33ab2cb738718d9ce48e402b06874ba083` |
| Cosmology package | `2911419332eae8d782054ae9b641ff4772a82e8f36b00705123795b90d580c45` |
| Pyodide version | `0.27.7` |

Canonical root: `dist/runtime_bundle`  
Staged copies: Expo / web / desktop asset Runtime Bundle trees (byte copies of canonical).

---

## 2. Runtime Capabilities

Runtime 1.0 is certified for the following capabilities:

| Capability | Status |
|------------|--------|
| Runtime Bundle | **Certified** |
| BundleTransport | **Certified** |
| RuntimeBootstrap | **Certified** |
| Runtime Contract | **Certified** |
| Runtime Certification | **Certified** |
| Browser Boot | **Certified** (`PYODIDE_BROWSER_BOOT_OK`) |
| Launcher Validation | **Certified** (parity with RuntimeBootstrap) |
| Runtime Invariants | **Certified** (`PASS 31 / 31`) |

Runtime 1.0 provides deterministic Bundle identity, transport-independent integrity verification, certified offline / packaged loading of interpreter and scientific assets, and a permanent architectural regression wall.

Runtime 1.0 does **not** perform scientific computation.

---

## 3. Validation History

| Phase | Permanently established |
|-------|-------------------------|
| **OBS-3G2 Phase 2** | Official Pyodide `indexURL` layout so packaged Runtime boots without repair shims |
| **OBS-3G2 Phase 3** | Runtime Contract validation before witness bind; browser cold-boot as a certification gate |
| **OBS-3G2 Phase 4** | Runtime Invariants Suite — permanent architectural regression wall (“Is Runtime 1.0 still Runtime 1.0?”) |
| **OBS-3G2 Phase 5** | Compatibility retirement — one layout, no aliases, no mirrors, no Node self-repair |
| **OBS-3G2 Phase 6** | Architecture lock — Runtime 1.0 declared frozen immutable infrastructure |
| **OBS-3G2 Phase 7** | This Release Certificate — historical completion record |

Supporting build integration (OBS-3G2-C) established Runtime Certification inside the project build after assemble / stage.

---

## 4. Architecture

Runtime 1.0 is the deterministic distribution and boot substrate for Orae Aevara.

At a high level:

```
Runtime Bundle (canonical members + manifest + provenance + witness)
        ↓
Runtime Contract (structure)
        ↓
Witness binding (identity)
        ↓
BundleTransport → RuntimeBundleVerifier → RuntimeBootstrap / certifyRuntimeBundleRoot
        ↓
Browser cold-boot + Launcher parity + Runtime Invariants
```

**Do not treat this certificate as a substitute for the architecture law.**  
Canonical references:

- [`RUNTIME_1_0_ARCHITECTURE.md`](./RUNTIME_1_0_ARCHITECTURE.md)
- [`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md)
- [`RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md`](./RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md)

---

## 5. Runtime Freeze

**Runtime 1.0 Architecture Frozen**

Runtime 1.0 is immutable infrastructure.

After Phase 6, architectural changes to Bundle structure, witness algorithm, BundleTransport, RuntimeBootstrap, certification pipeline, launcher validation, browser boot contract, Runtime Contract, or Runtime Invariants require a future **Runtime 2.0** effort.

Reference: [`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md)

---

## 6. Governance

Runtime version policy (summary):

| Class | Rule |
|-------|------|
| **Patch** | Implementation fixes, tooling, documentation — must preserve Runtime 1.0 architecture |
| **Minor** | Must never modify Runtime 1.0 architecture |
| **Major** | **Runtime 2.0** only |

Full policy: [`RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md`](./RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md)

---

## 7. Scientific Statement

**Runtime 1.0 contains no scientific computation.**

Scientific correctness is provided by the frozen **COSMOLOGY** layer (and Calendar scientific packages under their own certification regimes).

Runtime guarantees:

- deterministic execution substrate,
- Bundle identity and witness integrity,
- transport-independent verification (Filesystem ≡ URL),
- certification and launcher parity,
- packaged / offline loading of scientific assets.

Runtime must not redefine Cosmology or Calendar science to “make Runtime pass.”

---

## 8. Historical Record

| Field | Value |
|-------|-------|
| Completion / release date | 2026-07-11 |
| Runtime certification timestamp (G2-C artifact) | 2026-07-11T15:12:06.422Z |
| Certification authority | Runtime 1.0 Certified (R-5F) |
| Repository | OraeAevara |
| Runtime generation | OBS-3G2 |
| Certification pipeline version | `orae-runtime-certification-pipeline/v1` |
| Architecture freeze status | **ACTIVE / FROZEN** |
| Certificate phase | OBS-3G2 Phase 7 |

### Gate summary at certificate issuance

| Gate | Result |
|------|--------|
| Runtime Contract | PASS |
| Runtime Certification | PASS |
| Browser Boot | PASS (`PYODIDE_BROWSER_BOOT_OK`) |
| Launcher Parity | PASS |
| Runtime Invariants | PASS 31 / 31 |
| Architecture Freeze | ACTIVE |
| Bundle ID | Unchanged for this certificate instance |
| Witness | Unchanged for this certificate instance |

---

## 9. Certificate semantics — architecture vs instance

This Release Certificate is the **birth record** of Runtime 1.0 (OBS-3G2 Phase 7).

| Field | Meaning |
|-------|---------|
| Runtime Version `1.0` | Product lineage |
| Architecture Version `1.0` | Frozen structure / algorithms / contracts |
| Bundle ID / Witness in this certificate | Digests of the **first certified instance** at issuance |

**Do not require** every future Runtime 1.0 tree to match this certificate’s Bundle ID or Witness digest.

Later certified rebuilds may produce different instance digests while remaining Runtime 1.0 **architecture**, provided the frozen architecture is preserved ([`RUNTIME_1_0_FREEZE.md`](./RUNTIME_1_0_FREEZE.md)). Architectural drift requires Runtime 2.0.

Lineage: [`RUNTIME_1_0_HISTORY.md`](./RUNTIME_1_0_HISTORY.md)

## 10. How future tooling may claim Runtime 1.0

A Runtime Bundle may claim affiliation with Runtime 1.0 **architecture** when it satisfies the verification hints in `runtime_release_certificate.json`, including:

1. `manifest.runtime_version == "1.0"` and schema `orae-runtime-bundle/v1`
2. Live witness digest equals that tree’s `witnesses/bundle_manifest.sha256`
3. Official Pyodide index only; retired compatibility artifacts absent
4. `certifyRuntimeBundleRoot` PASS under `certified` / `enforce`
5. Browser cold-boot emits `PYODIDE_BROWSER_BOOT_OK`
6. Runtime Invariants PASS

Matching this certificate’s specific Bundle ID is **not** required for architecture affiliation.

---

**End of Runtime 1.0 Release Certificate**

Runtime 1.0 is historically complete.
