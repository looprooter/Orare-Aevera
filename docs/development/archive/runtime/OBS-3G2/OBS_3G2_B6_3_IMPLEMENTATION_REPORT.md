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
# OBS-3G2-B.6.3 â€” Runtime Bootstrap Transport Selection

**Phase:** OBS-3G2-B.6.3  
**Authority:** Runtime 1.0 Certified (R-5F)  
**Prerequisites:** OBS-3G2-B.6.1, OBS-3G2-B.6.2  
**Status:** Complete  
**Date:** 2026-07-10

---

## Summary

Formalized RuntimeBootstrap so every verification path resolves bytes through `createBundleTransport()` (via `selectBootstrapTransport`). Bootstrap resolves **where** the bundle is; the transport layer resolves **how** bytes are obtained. No certification policy weakening in this phase â€” filesystem-only enforce rejection is **retained until B.6.5**.

---

## Phase 1 â€” Shell root â†’ transport map

| Shell / context | Example root | Transport |
|-----------------|--------------|-----------|
| Dev / CI filesystem (expo + `repoRoot`) | `C:\â€¦\AstroApp\assets\runtime_bundle` | `FilesystemBundleTransport` |
| Web / desktop parity (`repoRoot`) | `dist/artifacts/â€¦/runtime_bundle` | `FilesystemBundleTransport` |
| Web export (packaged) | `/assets/runtime_bundle` | `UrlBundleTransport` |
| Tauri desktop (packaged) | `https://tauri.localhost/â€¦/assets/runtime_bundle` or `/assets/runtime_bundle` | `UrlBundleTransport` |
| Expo Metro alias (no `repoRoot`) | `@/assets/runtime_bundle` | `UrlBundleTransport` (URL-shaped) |

---

## Architecture before â†’ after

**Before (conceptual):**

```
Bootstrap
  â”œâ”€â”€ filesystem assumptions
  â””â”€â”€ URL assumptions (ad hoc)
```

**After:**

```
bootstrapRuntime()
  â†’ resolveShellRuntimeBundle()
  â†’ validateResolvedRuntimeBundle()
  â†’ selectBootstrapTransport(bundle.bundle_root)   // = createBundleTransport()
  â†’ verifyRuntimeBundleIntegrity({ transport })
       â†’ [enforce + non-FS root â†’ reject until B.6.5]
       â†’ verifyRuntimeBundle(bundle, transport)
  â†’ record diagnostics (dev/testing only)
```

No shell-specific verification branches.

---

## Diagnostics (non-production)

When `__DEV__` or policy is `development` / `testing`, bootstrap logs:

```
[Orae] Runtime Bundle root:
â€¦
[Orae] Transport:
FILESYSTEM | URL
[Orae] Verification:
PASS | FAIL | SKIP
```

Also stored via `getLastBootstrapTransportDiagnostics()` for tests. Not emitted under certified/production policy.

---

## Files created

| File | Role |
|------|------|
| `AstroApp/tests/test_runtime_bootstrap_transport.ts` | Shell root selection + bootstrap diagnostics + enforce URL gate |
| `docs/development/OBS_3G2_B6_3_IMPLEMENTATION_REPORT.md` | This report |

## Files modified

| File | Change |
|------|--------|
| `AstroApp/src/runtime/bootstrap/RuntimeBootstrap.ts` | `selectBootstrapTransport`, diagnostics, explicit transport injection |
| `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts` | Central `createBundleTransport`; **restore** FS-only enforce gate until B.6.5 |
| `AstroApp/src/runtime/bootstrap/index.ts` | Export new bootstrap transport helpers |

---

## Certification impact

| Concern | Result |
|---------|--------|
| Witness algorithm | **Unchanged** |
| Digest semantics | **Unchanged** |
| Runtime ABI | **Unchanged** |
| Scientific outputs | **Unchanged** |
| Certified enforce policy | **Unchanged** â€” URL roots still rejected under `enforce` (B.6.5 removes this) |

---

## Test evidence

```text
cd AstroApp
npx tsx tests/test_runtime_bootstrap_transport.ts
â†’ All 4 OBS-3G2-B.6.3 bootstrap transport tests passed.

npx tsx tests/test_runtime_bundle_url_transport.ts
â†’ All 6 OBS-3G2-B.6.2 URL transport tests passed.

npx tsx tests/test_runtime_bundle_verification.ts
â†’ All 13 OBS-3DF / OBS-3G2-B.6 verification tests passed.
```

---

## Completion checklist

| Criterion | Met? |
|-----------|------|
| RuntimeBootstrap resolves shell roots correctly | Yes |
| Transport selection centralized | Yes (`selectBootstrapTransport` â†’ `createBundleTransport`) |
| No bootstrap verification bypass of BundleTransport | Yes |
| FS roots â†’ filesystem transport | Yes |
| URL roots â†’ URL transport | Yes |
| Existing verification suites pass | Yes (13/13, 6/6) |
| Runtime certification semantics unchanged | Yes |
| Implementation report written | Yes |

---

## Deviations

| Item | Notes |
|------|------|
| FS-only gate restored | Earlier session work had removed enforce rejection for URL roots. B.6.3 contract requires retaining it until B.6.5 â€” restored. |
| `verifyRuntimeBundle` (direct) | Still verifies URL roots without the enforce gate (used by B.6.2 equivalence tests). Only `verifyRuntimeBundleIntegrity` under `enforce` applies the gate. |

---

## Remaining work after B.6.3

| Phase | Scope |
|-------|--------|
| **OBS-3G2-B.6.4** | Formal FS â†” URL certification equivalence gate |
| **OBS-3G2-B.6.5** | Remove filesystem-only rejection under certified policy |
| **OBS-3G2-B.6.6** | Launcher validation integration |
