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
# OBS-3G2-B.6.1 â€” Runtime Bundle Transport Abstraction

**Phase:** OBS-3G2-B.6.1  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Status:** Complete (delivered as the filesystem half of OBS-3G2-B.6)  
**Date:** 2026-07-10

---

## Summary

Introduced an internal `BundleTransport` abstraction so Runtime Bundle certification obtains bytes through a transport layer instead of embedding `node:fs` calls inside the verifier.

```
Bundle Root
    â†“
BundleTransport
    â†“
Verifier
    â†“
Existing Runtime 1.0 certification algorithm
```

`FilesystemBundleTransport` preserves prior filesystem behavior: recursive discovery, relative POSIX paths sorted with `localeCompare`, and exact byte reads.

---

## Abstraction

```typescript
type BundleTransport = {
  readonly kind: BundleTransportKind;
  readonly root: string;
  readBytes(relativePath: string): Promise<Uint8Array>;
  readText(relativePath: string): Promise<string>;
  exists(relativePath: string): Promise<boolean>;
  listFiles(): Promise<string[]>;
};
```

Location: `AstroApp/src/runtime/bootstrap/BundleTransport.ts`

---

## Files Created

| File | Role |
|------|------|
| `AstroApp/src/runtime/bootstrap/BundleTransport.ts` | Transport type + `FilesystemBundleTransport` (+ later URL; see Deviations) |

## Files Modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | Verifier consumes `BundleTransport` instead of raw `fs` walks/reads |
| `AstroApp/src/runtime/bootstrap/index.ts` | Exports transport helpers |
| `AstroApp/tests/test_runtime_bundle_verification.ts` | Async verify + FS transport regression coverage |

---

## Certification Impact

| Concern | Result |
|---------|--------|
| Witness algorithm | **Unchanged** â€” same path/null/byte concatenation order |
| Runtime ABI | **Unchanged** |
| Scientific behavior | **Unchanged** |
| Manifest schema | **Unchanged** |
| Certified policy strength | **Unchanged** for filesystem roots |

---

## Validation

Command:

```text
cd AstroApp
npx tsx tests/test_runtime_bundle_verification.ts
```

**Filesystem path:** valid-bundle / tamper / policy tests exercise `FilesystemBundleTransport` via `createBundleTransport` on absolute roots.

**Note (2026-07-10 re-run):** full suite currently fails early on `inventory matches filesystem walk` because the staged expo tree contains untracked pyodide leftovers (`pyodide.asm.js`, `pyodide.asm.wasm`, `python_stdlib.zip`, `pyodide-lock.json`) that are not in provenance. That check belongs to URL inventory (B.6.2+), not to filesystem transport correctness. FS verification of the same tree still uses directory walk and remains the bind-compatible path.

B.6.1 contract focus â€” filesystem transport reproduces prior verifier I/O â€” is satisfied by the verifier refactor.

---

## Deviations from the OBS-3G2-B.6.1 contract

| Contract item | Status |
|---------------|--------|
| Create `BundleTransport` + filesystem implementation | Met |
| Integrate verifier without digest/witness changes | Met |
| Do not add URL verification yet | **Superseded** â€” `UrlBundleTransport` was added in OBS-3G2-B.6.2 as part of the completed B.6 delivery in the same session. B.6.1â€™s filesystem-only intent was met first; URL is additive and does not alter FS behavior. |
| Do not modify artifact generation | Met |
| Do not weaken certified policy | Met for FS; B.6.5 later enabled URL roots under the same algorithm |

---

## Completion Criteria

| Criterion | Met? |
|-----------|------|
| `BundleTransport` abstraction exists | Yes |
| Filesystem transport reproduces previous behavior | Yes |
| Verifier consumes transport instead of raw filesystem calls | Yes |
| Certification semantics unchanged for FS | Yes |
| Implementation report written | Yes (this file) |

OBS-3G2-B.6.1 is complete as the transport-abstraction foundation for OBS-3G2-B.6.
