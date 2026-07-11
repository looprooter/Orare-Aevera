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
# OBS-3G2 Phase 6 â€” Runtime Architecture Lock

**Phase:** OBS-3G2 Phase 6  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2 Phase 5 complete  
**Status:** Complete  
**Date:** 2026-07-11

---

## Mission

Officially freeze Runtime 1.0 architecture and establish it as immutable infrastructure.

Documentation and governance only. No Runtime implementation changes. No Bundle ID / witness / scientific behavior changes.

---

## Files created

| Path | Role |
|------|------|
| `docs/runtime/README.md` | Index of governing Runtime 1.0 docs |
| `docs/runtime/RUNTIME_1_0_FREEZE.md` | Official freeze declaration |
| `docs/runtime/RUNTIME_1_0_ARCHITECTURE.md` | Canonical architecture reference |
| `docs/runtime/RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md` | Version policy, governance rules, frozen directories |
| `docs/development/OBS_3G2_PHASE6_RUNTIME_ARCHITECTURE_LOCK.md` | This phase report |

## Files modified

None (implementation / Bundle / witness unchanged).

---

## Runtime Freeze declaration

**Runtime 1.0 Architecture Frozen** â€” see `docs/runtime/RUNTIME_1_0_FREEZE.md`.

Immutable without Runtime 2.0:

- Runtime Bundle structure
- Witness algorithm
- BundleTransport
- RuntimeBootstrap
- Certification pipeline
- Launcher validation
- Browser boot contract
- Runtime Contract
- Runtime Invariants

Bug fixes allowed only when they preserve Runtime 1.0 architecture.

---

## Runtime Architecture documents

`docs/runtime/RUNTIME_1_0_ARCHITECTURE.md` covers:

1. Runtime Bundle layout, members, manifest, provenance, witnesses  
2. Runtime Contract philosophy and validation rules  
3. Witness system (generation, determinism, identity)  
4. Full certification pipeline  
5. BundleTransport / Verifier / Certification / Bootstrap boundaries  
6. Launcher parity  
7. Browser boot (`loadPyodide({ indexURL })`, offline/packaged guarantees)  
8. Every Runtime Invariant category and what it protects  
9. Relationship to Cosmology / Calendar science  

---

## Runtime governance rules

Documented in `docs/runtime/RUNTIME_1_0_VERSIONING_AND_GOVERNANCE.md`:

- Freeze wins over silent architectural drift  
- One integrity path  
- Contract before bind  
- No compatibility revival  
- Invariants enforce architecture  
- Science separate from Runtime  
- Shell stages are copies only  

---

## Runtime versioning policy

| Class | Rule |
|-------|------|
| Patch | Implementation fixes, tooling, docs â€” architecture unchanged |
| Minor | Must never modify Runtime 1.0 architecture |
| Major | Runtime 2.0 only |

---

## Frozen directories

Primary frozen ownership (see governance doc for full table):

- `buildlib/runtime_bundle*.py`, `buildlib/pyodide_runtime.py`
- `AstroApp/src/runtime/bootstrap/**` (architecture modules)
- `AstroApp/tests/runtime_invariants/**`
- Certification / browser-boot / invariants scripts
- `docs/runtime/**`

Active development remains above Runtime (UI, Oracle, Interpretation, packaging shells, science under their own regimes).

---

## Validation results

| Gate | Result |
|------|--------|
| Runtime Certification | PASS (all shells) |
| Launcher Validation | PASS (2/2 parity) |
| Runtime Invariants | PASS 31 / 31 |
| Browser Boot | `PYODIDE_BROWSER_BOOT_OK 3.12.7` |
| Bundle ID | **Unchanged** `33450a6cfdf6465bb30c9b67b575231a771c7ec27359511d1e959f6556a15452` |
| Witness | **Unchanged** `d57924aac8028b74de823532fb9ffaf084a26ba6407e48b91a18843ab5490289` |

---

## Deviations from Runtime 1.0 architecture

**None.** Phase 6 added governing documentation only.

---

## Remaining work

| Phase | Purpose |
|-------|---------|
| **OBS-3G2 Phase 7** | Runtime Release Certificate â€” `runtime_release_certificate.json` + `.md` birth certificate |
| **OBS-3G2-D** | Documentation / UAEC retirement |

Scientific behavior remains byte-for-byte identical.
