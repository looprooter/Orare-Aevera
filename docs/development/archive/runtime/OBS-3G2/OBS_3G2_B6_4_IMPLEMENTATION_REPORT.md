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
# OBS-3G2-B.6.4 â€” Runtime Bundle FS â†” URL Equivalence Certification Gate

**Phase:** OBS-3G2-B.6.4  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-B.6.1, B.6.2, B.6.3  
**Status:** Complete  
**Date:** 2026-07-10

---

## Mission

Promote filesystem â†” URL Runtime Bundle equivalence from ad-hoc tests into a **named certification gate**.

Given identical Runtime Bundle bytes, transport medium must not affect certification identity:

| Layer | Requirement |
|-------|-------------|
| Inventory | FS `listFiles()` â‰¡ URL inventory (manifest + provenance) |
| Witness | `computeBundleManifestWitnessDigest(FS)` â‰¡ `(URL)` |
| Certification | `verifyRuntimeBundle(FS)` â‰¡ `verifyRuntimeBundle(URL)` |
| Tamper | FAIL categories match across transports |

**No policy changes.** Filesystem-only enforce rejection remains until B.6.5.

---

## Certification gate location

| Symbol | File |
|--------|------|
| `compareRuntimeBundleTransportEquivalence()` | `AstroApp/src/runtime/bootstrap/RuntimeBundleTransportEquivalence.ts` |
| `assertRuntimeBundleTransportEquivalence()` | same (throws `RuntimeDeterminismError` with diverged **layer**) |
| Suite | `AstroApp/tests/test_runtime_bundle_equivalence.ts` |

Failure messages identify layer: `inventory` | `witness` | `certification`.

---

## Architecture

```
known-good Runtime Bundle (temp copy)
        â”‚
        â”œâ”€â”€ FilesystemBundleTransport(fs path)
        â”‚
        â””â”€â”€ UrlBundleTransport(http://127.0.0.1:â€¦/)
                â”‚
                v
assertRuntimeBundleTransportEquivalence()
                â”‚
                â”œâ”€â”€ inventory
                â”œâ”€â”€ witness digest
                â””â”€â”€ verifyRuntimeBundle()
```

Uses the **same** `computeBundleManifestWitnessDigest` / `verifyRuntimeBundle` â€” no duplicate hashing.

Temp copies only; live `dist/` / `AstroApp/assets/` / shell bundles are not mutated.

---

## Files created

| File | Role |
|------|------|
| `AstroApp/src/runtime/bootstrap/RuntimeBundleTransportEquivalence.ts` | Named equivalence gate |
| `AstroApp/tests/test_runtime_bundle_equivalence.ts` | Gate suite (local HTTP + tamper parity) |
| `docs/development/OBS_3G2_B6_4_IMPLEMENTATION_REPORT.md` | This report |

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/index.ts` | Export equivalence gate APIs |

No changes to witness algorithm, RuntimeBundleVerifier policy, launcher, or build.

---

## Evidence of FS â†” URL equivalence

```text
cd AstroApp
npx tsx tests/test_runtime_bundle_equivalence.ts
```

```
equivalence gate PASS... OK
inventory / witness / certification layers... OK
tamper parity (manifest identity)... OK
tamper parity (member integrity)... OK
assert identifies inventory layer... OK
All 5 OBS-3G2-B.6.4 equivalence gate tests passed.
```

Regression suites:

| Suite | Result |
|-------|--------|
| `test_runtime_bundle_url_transport.ts` | 6/6 PASS |
| `test_runtime_bundle_verification.ts` | 13/13 PASS |
| `test_runtime_bootstrap_transport.ts` | 4/4 PASS |

---

## Runtime 1.0 certification impact

| Concern | Impact |
|---------|--------|
| Witness algorithm | **Unchanged** |
| Scientific outputs | **Unchanged** |
| Runtime ABI / Kernel | **Unchanged** |
| Certified enforce policy | **Unchanged** (URL roots still rejected under enforce until B.6.5) |
| Artifact generation | **Unchanged** |

---

## Deviations

**None** relative to the OBS-3G2-B.6.4 contract.

Temp-copy sanitization (drop untracked pyodide leftovers) remains a test fixture concern so FS walk matches certified inventory; the gate itself compares transports on that certified-shaped tree.

---

## Remaining work

| Phase | Scope |
|-------|--------|
| **OBS-3G2-B.6.5** | Remove filesystem-only rejection under certified `enforce` |
| **OBS-3G2-B.6.6** | Launcher validation integration |

---

## Final acceptance

A Runtime Bundle served over URL transport and the same bytes accessed via filesystem transport produce **identical certification identity**. Policy, science, and witness algorithm unchanged.
