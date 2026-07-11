# OBS-3G2-B.6.6 — Launcher Validation Integration

**Phase:** OBS-3G2-B.6.6  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-B.6.1–B.6.5  
**Status:** Complete  
**Date:** 2026-07-10

---

## Mission

Unify launcher validation with Runtime Bootstrap so every validation path uses the **same** Runtime Bundle verifier.

One certification implementation. No launcher-specific approximation. No duplicate verifier.

---

## Launcher call graph — before → after

### Before

```
orae_aevara_launcher.py validate
  → lightweight / parallel checks
  → (later) verify_runtime_bundle.ts calling verifyRuntimeBundle() only
```

### After

```
orae_aevara_launcher.py validate
  → _verify_runtime_bundles()
       → npx tsx AstroApp/scripts/verify_runtime_bundle.ts --mode=enforce <roots>
            → certifyRuntimeBundleRoot()
                 → loadRuntimeBundleManifest
                 → buildResolvedRuntimeBundle
                 → validateResolvedRuntimeBundle
                 → selectBootstrapTransport()     # same as RuntimeBootstrap
                 → verifyRuntimeBundleIntegrity() # same as RuntimeBootstrap
            → formatRuntimeBundleCertificationReport()
```

Packaged Runtime remains:

```
RuntimeBootstrap.bootstrapRuntime()
  → selectBootstrapTransport()
  → verifyRuntimeBundleIntegrity()
```

---

## Runtime verification flow

```
Bundle root
    → BundleTransport (Filesystem | URL)
    → verifyRuntimeBundleIntegrity (enforce)
    → Runtime 1.0 witness + member + provenance checks
```

Shared entry for launcher and future OBS-3G2-C:

`certifyRuntimeBundleRoot()` in `RuntimeBundleCertification.ts`

---

## Normalized reporting

Successful / failed certification prints:

| Field | Example |
|-------|---------|
| Runtime Bundle location | absolute path or URL |
| Transport | `FILESYSTEM` / `URL` |
| Runtime policy | `certified (enforce)` |
| Bundle identity | `bundle_id` |
| Witness | sha256 hex |
| Certification status | `PASS` / `FAIL` |
| Failures | `RuntimeDeterminismError` categories |

No launcher-specific integrity wording.

---

## Files created

| File | Role |
|------|------|
| `AstroApp/src/runtime/bootstrap/RuntimeBundleCertification.ts` | Canonical certify entry + report formatter |
| `AstroApp/tests/test_launcher_runtime_validation_parity.ts` | Launcher ↔ bootstrap parity |
| `docs/development/OBS_3G2_B6_6_IMPLEMENTATION_REPORT.md` | This report |

## Files modified

| File | Change |
|------|--------|
| `AstroApp/scripts/verify_runtime_bundle.ts` | Uses `certifyRuntimeBundleRoot` + normalized report |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export certification APIs (+ restore equivalence exports) |
| `scripts/dev/orae_aevara_launcher.py` | Invoke canonical CLI; surface report as `info` / errors |
| `AstroApp/package.json` | `verify-runtime-bundle` script |

---

## Evidence

### Suites

| Suite | Result |
|-------|--------|
| `test_runtime_bundle_verification.ts` | **13/13 PASS** |
| `test_runtime_bundle_url_transport.ts` | **6/6 PASS** |
| `test_runtime_bundle_equivalence.ts` | **5/5 PASS** |
| `test_runtime_bootstrap_transport.ts` | **4/4 PASS** |
| `test_launcher_runtime_validation_parity.ts` | **2/2 PASS** |

### Launcher ↔ package parity

Parity suite proves:

- Valid expo root: launcher `certifyRuntimeBundleRoot` **PASS** ≡ bootstrap `verifyRuntimeBundleIntegrity` **PASS** (same transport label, witness, bundle id)
- Tampered root (missing witness): launcher **FAIL** ≡ bootstrap throws `RuntimeDeterminismError` with `Runtime integrity verification failed.`

### CLI

```text
npx tsx scripts/verify_runtime_bundle.ts --mode=enforce <expo-root>
→ Certification status: PASS
```

Default multi-root CLI may **FAIL** when staged `dist/.../runtime_bundle` trees are stale relative to witnesses — the same integrity failure packaged bootstrap would see for those bytes. Restage via `build_project` restores multi-root PASS.

---

## Provenance chain restored

```
WASM
 ↓
UAEC
 ↓
Runtime Bundle (assemble + bind)
 ↓
Shell staging
 ↓
BundleTransport (FS | URL)
 ↓
verifyRuntimeBundleIntegrity   ← single verifier
 ↓
Launcher validate ═══ RuntimeBootstrap ═══ (ready for G2-C)
```

---

## Runtime 1.0 certification impact

| Concern | Result |
|---------|--------|
| Witness algorithm | **Unchanged** (byte-for-byte identical) |
| Bundle format / transport | **Unchanged** |
| Scientific behavior | **Unchanged** |
| Bootstrap semantics | **Unchanged** (still calls integrity directly; shared helper is the CLI/G2-C face) |

---

## Deviations

**None** from the OBS-3G2-B.6.6 contract.

Note: multi-root default certification fails until shell-staged trees are witness-fresh; this is integrity enforcement, not a divergent launcher rule.

---

## Remaining work before OBS-3G2-C

1. Wire `certifyRuntimeBundleRoot` / `scripts/certify_runtime.py` into `build_project.py` (Option A) after release.lock  
2. Ensure shell stages stay witness-fresh so multi-root launcher validate stays green after every build  
3. Optional: packaged desktop smoke that URL root under enforce matches launcher FS certification of the embedded frontend tree  
4. OBS-3G2-D docs / UAEC retirement  

Scientific behavior must remain byte-for-byte identical.
