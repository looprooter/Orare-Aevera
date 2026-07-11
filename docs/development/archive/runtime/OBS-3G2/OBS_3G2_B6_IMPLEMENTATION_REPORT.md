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
# OBS-3G2-B.6 â€” Transport-Independent Runtime Bundle Verification

**Phase:** OBS-3G2-B.6  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisite:** OBS-3G2-B / B.5  
**Status:** Complete  
**Date:** 2026-07-10

---

## Mission

Make Runtime Bundle verification transport-independent while preserving the Runtime 1.0 certification model.

**Core principle:** A Runtime Bundle is certified by its contents, not by the storage medium used to access it.

---

## What did not change

- Runtime Bundle format / `manifest.json` schema
- `bundle_manifest.sha256` witness algorithm (byte stream composition + ordering)
- Runtime ABI / RuntimeKernel / Bootstrap contract
- Calendar / Cosmology artifacts / scientific behavior

Runtime 1.0 certification remains byte-for-byte identical for the same bytes.

---

## Architecture

```
Bundle Root
  â”œâ”€ FilesystemBundleTransport  (node:fs walk + read)
  â””â”€ UrlBundleTransport         (fetch + manifest inventory)
           â†“
     identical byte stream
           â†“
     verifyRuntimeBundle()      â† single verifier
           â†“
     identical witness digest
```

### Transport layer (`BundleTransport.ts`)

| Type | Responsibility |
|------|----------------|
| `BundleTransport` | `readBytes` / `readText` / `exists` / `listFiles` |
| `FilesystemBundleTransport` | Recursive directory walk |
| `UrlBundleTransport` | `fetch` each member; `listFiles` from manifest + pyodide provenance |
| `createBundleTransport(root)` | URL-shaped roots â†’ URL; Node filesystem â†’ FS |

URL inventory reconstructs the full member list from `manifest.json` + `pyodide_runtime_provenance.json` (the manifest becomes the directory). Proven by test: inventory â‰¡ filesystem walk on a well-formed bundle.

### Verifier (`RuntimeBundleVerifier.ts`)

- Single async `verifyRuntimeBundle(bundle, transport?)`
- Single async `verifyRuntimeBundleIntegrity` â€” **filesystem-only rejection removed**
- Portable `sha256Bytes` (Web Crypto / Node crypto)
- Sync helper `computeBundleManifestWitnessDigestSync` for Node rebind / offline heal only

No `verifyFilesystem` / `verifyURL` fork.

---

## Call graph

```
bootstrapRuntime()
  â””â”€ resolveShellRuntimeBundle()
  â””â”€ validateResolvedRuntimeBundle()
  â””â”€ await verifyRuntimeBundleIntegrity(bundle)
       â””â”€ createBundleTransport(bundle.bundle_root)   # FS or URL
       â””â”€ await verifyRuntimeBundle(bundle, transport)
            â”œâ”€ computeBundleManifestWitnessDigest (via transport)
            â”œâ”€ calendar member hashes
            â”œâ”€ cosmology package hash
            â””â”€ pyodide provenance hashes
  â””â”€ recordRuntimeAttestation(...)
```

**Transport selection:** `createBundleTransport` â€” `https?://`, `/assets/`, `@/` â†’ URL; Node absolute/relative path â†’ filesystem.

---

## Implementation sequence (completed)

| Step | Result |
|------|--------|
| B6.1 | Byte acquisition separated into `BundleTransport` |
| B6.2 | `UrlBundleTransport` + `inventoryFromManifestAndProvenance` |
| B6.3 | `RuntimeBootstrap` awaits verifier; transport auto-selected from root |
| B6.4 | Equivalence test: FS digest === URL digest (local HTTP server) |
| B6.5 | Filesystem-only gate removed from `verifyRuntimeBundleIntegrity` |
| B6.6 | `AstroApp/scripts/verify_runtime_bundle.ts` + launcher `validate` invokes it |

---

## Files created

| File | Role |
|------|------|
| `AstroApp/src/runtime/bootstrap/BundleTransport.ts` | Transport abstraction |
| `AstroApp/scripts/verify_runtime_bundle.ts` | CLI used by launcher / CI |
| `docs/development/OBS_3G2_B6_IMPLEMENTATION_REPORT.md` | This report |

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | Transport-agnostic async verifier; FS gate removed |
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | `await verifyRuntimeBundleIntegrity` |
| `AstroApp/src/runtime/bootstrap/OfflineCertification.ts` | Async verify; sync digest for witness heal |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export transport + sync digest helpers |
| `AstroApp/tests/test_runtime_bundle_verification.ts` | Await + B6.4 equivalence / inventory tests |
| `AstroApp/tests/certify_runtime.ts` | Await verification |
| `scripts/dev/orae_aevara_launcher.py` | `validate` runs TS verifier (non-sealed) |

---

## Evidence â€” transport equivalence

From `npx tsx tests/test_runtime_bundle_verification.ts`:

```
inventory matches filesystem walk... OK
valid bundle passes verification... OK
filesystem vs URL transport equivalence... OK
â€¦ (13 tests total)
All 13 OBS-3DF / OBS-3G2-B.6 verification tests passed.
```

Equivalence test serves the same temp bundle over `http://127.0.0.1`, then asserts:

- `listFiles()` FS â‰¡ URL inventory
- `computeBundleManifestWitnessDigest` FS â‰¡ URL
- `verifyRuntimeBundle` certification witness identical

---

## Filesystem vs URL certification comparison

| Aspect | Filesystem | URL |
|--------|------------|-----|
| Byte source | `fs.readFileSync` | `fetch` |
| Member list | Directory walk | Manifest + provenance inventory |
| Digest algorithm | Identical | Identical |
| Member hash checks | Identical | Identical |
| Policy modes | enforce / warn / skip | Same |

---

## Deviations from Runtime 1.0 certification

**None** for the witness algorithm or scientific outputs.

Behavioral change (intentional): certified Runtime no longer refuses URL roots before digest computation. URL roots are verified with the same algorithm.

---

## Launcher validation

`validate_environment` (non-sealed) now runs:

```
npx tsx AstroApp/scripts/verify_runtime_bundle.ts
```

against any present roots among:

- `dist/runtime_bundle`
- `AstroApp/assets/runtime_bundle`
- `dist/artifacts/frontend/assets/runtime_bundle`
- `dist/artifacts/desktop/assets/runtime_bundle`

Sealed desktop packages skip the Node verifier (no `npx` in product layout).

**Note:** If shell-staged `dist/.../runtime_bundle` trees are stale relative to their witnesses, validate fails â€” correctly, because packaged bootstrap would also fail after B6.5. Restage via `build_project` / shell stage.

---

## Remaining work before OBS-3G2-C

1. Confirm packaged desktop / web bootstrap succeeds end-to-end with URL transport (manual / UI).
2. Ensure shell-staged bundles stay witness-fresh after assemble (no post-bind mutation).
3. **OBS-3G2-C** â€” Wire `certify-runtime` into build/preflight once packaged bootstrap is green.
4. **OBS-3G2-D** â€” Docs / UAEC retirement messaging.

Scientific behavior must remain byte-for-byte identical.
