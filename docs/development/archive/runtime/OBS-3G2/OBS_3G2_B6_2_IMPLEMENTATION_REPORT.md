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
# OBS-3G2-B.6.2 â€” URL Runtime Bundle Transport

**Phase:** OBS-3G2-B.6.2  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisite:** OBS-3G2-B.6.1  
**Status:** Complete  
**Date:** 2026-07-10

---

## Mission

Extend `BundleTransport` with `UrlBundleTransport` so Runtime Bundle verification can obtain bytes from URL roots while preserving byte-for-byte equivalence with filesystem verification.

The transport layer changes. Certification logic does not.

```
FilesystemBundleTransport â”€â”€â”
                            â”œâ”€â”€â–º RuntimeBundleVerifier (unchanged algorithm)
UrlBundleTransport â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

---

## Implementation

### B6.2.1 `UrlBundleTransport`

In `AstroApp/src/runtime/bootstrap/BundleTransport.ts`:

| Method | Behavior |
|--------|----------|
| `readBytes` / `readText` | `fetch` relative member |
| `exists` | fetch attempt |
| `listFiles` | Reconstruct from `manifest.json` + `pyodide_runtime_provenance.json` via `inventoryFromManifestAndProvenance` |

Ordering: `localeCompare` on relative POSIX paths â€” same as filesystem walk.

### B6.2.2 Transport selection

`createBundleTransport(root)`:

| Root shape | Transport |
|------------|-----------|
| `http://` / `https://` / `/assets/` / `@/` | `UrlBundleTransport` |
| Node filesystem path | `FilesystemBundleTransport` |

Verifier does not branch on root type.

### B6.2.3 Verification integration

Single path:

```
verifyRuntimeBundle(bundle)
  â†’ createBundleTransport(bundle.bundle_root)   # or injected transport
  â†’ same witness / member / provenance checks
```

No `verifyFilesystemBundle` / `verifyUrlBundle`.

### Staging hygiene (supporting equivalence)

`buildlib/pyodide_runtime.py`:

- `assert_pyodide_tree_matches_provenance` â€” fails if on-disk pyodide tree has files not listed in provenance
- Called after stage and from `assert_pyodide_runtime_provenance`

Prevents untracked leftovers (`pyodide.asm.*`, `python_stdlib.zip`, root `pyodide-lock.json`) from breaking FS walk â‰¡ URL inventory on the next clean assemble.

**Note:** Live staged trees may still contain leftovers until reassemble. Equivalence tests sanitize **temp copies only** (do not mutate live witnesses).

---

## Files created

| File | Role |
|------|------|
| `AstroApp/tests/test_runtime_bundle_url_transport.ts` | Dedicated B.6.2 URL equivalence + tamper suite |
| `docs/development/OBS_3G2_B6_2_IMPLEMENTATION_REPORT.md` | This report |

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/BundleTransport.ts` | B.6.2 docs; `UrlBundleTransport` + inventory (present from earlier work, confirmed) |
| `AstroApp/tests/test_runtime_bundle_verification.ts` | Sanitize temp trees for inventory/URL equivalence |
| `buildlib/pyodide_runtime.py` | Reject untracked pyodide files after stage / assert |

---

## Runtime certification impact

| Concern | Impact |
|---------|--------|
| Witness algorithm | **Unchanged** |
| Member / provenance hashing | **Unchanged** |
| Runtime ABI / Kernel | **Unchanged** |
| Scientific outputs | **Unchanged** |
| Certified policy | **Unchanged** (this phase does not remove FS-only gate â€” that is B.6.5) |

---

## Witness algorithm impact

**None.** Same path/null/byte concatenation. Only the source of bytes differs (`fs` vs `fetch`).

---

## Test evidence

```text
cd AstroApp
npx tsx tests/test_runtime_bundle_url_transport.ts
```

```
transport selection FS vs URL... OK
inventory equivalence... OK
witness digest equivalence... OK
verification equivalence... OK
URL manifest tamper fails like filesystem... OK
URL member tamper integrity failure... OK
All 6 OBS-3G2-B.6.2 URL transport tests passed.
```

```text
npx tsx tests/test_runtime_bundle_verification.ts
```

```
All 13 OBS-3DF / OBS-3G2-B.6 verification tests passed.
```

---

## Completion checklist

| Criterion | Met? |
|-----------|------|
| `UrlBundleTransport` exists | Yes |
| URL roots resolve via `createBundleTransport` | Yes |
| Filesystem transport behavior unchanged | Yes |
| Verifier has no URL-specific certification logic | Yes |
| URL inventory equals filesystem inventory (certified tree) | Yes |
| URL witness equals filesystem witness | Yes |
| Tampered URL bundle fails certification | Yes |
| Runtime ABI unchanged | Yes |
| Scientific Runtime unchanged | Yes |
| Implementation report written | Yes |

---

## Deviations

| Item | Notes |
|------|------|
| Live staged leftovers | Not deleted in this phase (destructive). Tests sanitize temp copies. Next `assemble_runtime_bundle` + provenance assert will refuse dirty pyodide trees. |
| B.6.3â€“B.6.6 | Partially present from earlier session work; treated as **remaining formal phases** below â€” B.6.2 does not claim them complete. |

---

## Remaining OBS-3G2-B.6 work

| Phase | Scope |
|-------|--------|
| **B.6.3** | Bootstrap transport selection (wire shell roots â†’ transport; formalize) |
| **B.6.4** | FS â†” URL equivalence proof as a named certification gate (may fold dedicated suite into certify) |
| **B.6.5** | Remove filesystem-only rejection under certified policy |
| **B.6.6** | Launcher verification integration |

Also: clean reassemble so live `AstroApp/assets/runtime_bundle` has no untracked pyodide files (required before packaged URL bootstrap matches FS-bound witnesses on contaminated trees).
