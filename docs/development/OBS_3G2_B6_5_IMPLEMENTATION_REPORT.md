# OBS-3G2-B.6.5 — Certified URL Runtime Bundle Verification Enablement

**Phase:** OBS-3G2-B.6.5  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-B.6.1–B.6.4  
**Status:** Complete  
**Date:** 2026-07-10

---

## Summary

Removed the temporary filesystem-only restriction from certified Runtime Bundle verification.

After OBS-3G2-B.6.4 proved FS ↔ URL transport equivalence, certified `enforce` may accept any supported `BundleTransport` (filesystem or URL). Storage medium is not part of Runtime identity.

---

## Before → After

**Before (B.6.3 safety gate):**

```
Certified enforce
  Filesystem root → verifyRuntimeBundle()
  URL root        → reject before digest ("Runtime integrity verification failed.")
```

**After (B.6.5):**

```
Certified enforce
  Filesystem root ─┐
                   ├─ BundleTransport → verifyRuntimeBundle() → same certification identity
  URL root ────────┘
```

Certified enforce still requires: valid manifest, witness digest, member hashes, calendar artifacts, cosmology package hash, pyodide provenance.

---

## Policy change

The filesystem-only restriction was a **temporary bootstrap safety gate** removed after transport equivalence certification (B.6.4). It was not part of Runtime 1.0 witness semantics.

---

## Files created

| File | Role |
|------|------|
| `docs/development/OBS_3G2_B6_5_IMPLEMENTATION_REPORT.md` | This report |

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | Removed enforce + non-FS rejection; removed `bundleSupportsFilesystemVerification` |
| `AstroApp/src/runtime/bootstrap/index.ts` | Dropped obsolete filesystem-only export |
| `AstroApp/tests/test_runtime_bootstrap_transport.ts` | Expect certified URL enforce **PASS** (local HTTP fixture) |

Retained: `isFilesystemBundleRoot` / `isUrlBundleRoot` for **transport selection** (not policy gates).  
`bundleSupportsVerification(root)` documents that any BundleTransport-capable root is eligible.

---

## Certification impact

| Concern | Result |
|---------|--------|
| Witness algorithm | **Unchanged** |
| Digest semantics | **Unchanged** |
| Runtime identity | **Unchanged** (content-based) |
| Scientific behavior | **Unchanged** |
| Runtime ABI / Kernel | **Unchanged** |

---

## Validation evidence

```text
cd AstroApp
npx tsx tests/test_runtime_bundle_verification.ts   → 13/13 PASS
npx tsx tests/test_runtime_bundle_url_transport.ts → 6/6 PASS
npx tsx tests/test_runtime_bundle_equivalence.ts   → 5/5 PASS
npx tsx tests/test_runtime_bootstrap_transport.ts  → 4/4 PASS
  including: certified enforce accepts URL transport... OK
```

---

## Deviations

**None** from the OBS-3G2-B.6.5 contract.

**Local hygiene (not a contract deviation):** During validation, staged expo tree had a single corrupted file (`engines/cosmology/pyodide/stdlib/dis.py`) vs provenance. Restored from canonical `dist/runtime_bundle` and rebound the expo witness so suites could run. Unrelated to the policy change.

---

## Completion criteria

| Criterion | Met? |
|-----------|------|
| Certified enforce accepts URL BundleTransport | Yes |
| Filesystem verification unchanged | Yes |
| URL verification reaches digest verification | Yes |
| Tampered URL bundles fail correctly | Yes (URL + equivalence suites) |
| FS ↔ URL equivalence gate still passing | Yes |
| No witness algorithm changes | Yes |
| Runtime ABI unchanged | Yes |
| Scientific behavior unchanged | Yes |
| Implementation report written | Yes |

---

## Remaining work

**OBS-3G2-B.6.6**

- Launcher validation integration  
- Full preflight/runtime certification parity  
- Ensure CLI validation matches packaged runtime guarantees  
