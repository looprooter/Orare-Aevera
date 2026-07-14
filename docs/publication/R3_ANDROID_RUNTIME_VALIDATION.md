# R-2.5 + R-3 — Device Validation, Runtime Audit & Artifact Canonicalization

**Status:** in progress (rebuild after FilePermissionModule root-cause repair)  
**Date:** 2026-07-14

## Absolute rules (honored)

- Scientific behavior remains byte-for-byte identical (Runtime Bundle / Calendar / COSMOLOGY / UAEC / witnesses / snapshot schema untouched by design).
- Only Android runtime hosting, transport, asset loading, packaging, and developer tooling may change.
- BUILD_GRAPH / REL authority unchanged.

---

## R-2.5 — Device Validation (instrumentation)

**Purpose:** turn every pending boot step into unmistakable `PASS` / `FAIL`.

**Filter:**

```bash
adb logcat | findstr /C:"[Orae STAGE]"
```

**Canonical stages** (`AstroApp/src/runtime/stageLog.ts` + `mobile_runtime/host/host.js`):

```text
Launch App
BackendProviderRelease
assets materialized
HostBridge mounted
WebView created
host.html loaded
host.js executed
loadPyodide()
Python ready
Runtime Bundle mounted
COSMOLOGY imported
heartbeat
Runtime bootstrap
render UI
(+ cosmology.state / return result when exercised)
```

No new architecture — log markers only.

---

## R-3-A/B — Launch + Runtime Audit (emulator evidence)

### Launch method

Preferred: `expo run:android` / release APK install on emulator `Medium_Phone_API_36.0` (physical Galaxy S10 not attached in session).

### First-failure evidence (pre-repair)

**Before any `[Orae STAGE]` line:**

```text
java.lang.NoClassDefFoundError / ClassNotFoundException:
  expo.modules.filesystem.legacy.FilePermissionModule
```

Stack: Expo modules init → legacy FileSystem package → fatal on cold start.  
App surface: DevLauncher error activity.  
Log capture: `dist/_r3_release_logcat.txt`

### Complete intended startup chain (audit template)

```text
Android process start
  → React Native / ExpoModules init
  → RootLayout (Launch App)
  → BackendProviderRelease
  → PyodideHost materialize assets
  → HostBridge + WebView
  → host.html / host.js
  → loadPyodide() / Python ready
  → Runtime Bundle mount / COSMOLOGY import / heartbeat
  → RuntimeBootstrapProvider / Calendar / UAEC path
  → render UI
```

Pre-repair observation: chain aborted at **ExpoModules native init** (upstream of every JS stage).

---

## R-3-C — Audit the audit

| Challenge | Finding |
|-----------|---------|
| Is FilePermissionModule the first failure? | **Yes** — fatal native before Hermes/JS; no stage markers. |
| First visible vs first real? | Same — not a masked UI symptom. |
| Earlier exception? | No earlier recoverable exception in the stage path; native ClassNotFound is the gate. |
| Architectural vs symptomatic? | **Symptomatic packaging / version skew** — APK linked against obsolete FileSystem that still constructed `FilePermissionModule`; current `expo-file-system@56.0.8` has **no** such class (uses `FilePermissionService`). Repair = align dependency + clean native rebuild + stop calling `/legacy` APIs. |
| Masking upstream? | N/A until this crash is gone. |

---

## R-3-D — Confirmed repairs

1. **`npx expo install expo-file-system`** → `~56.0.8` (SDK-aligned).
2. Removed all `expo-file-system/legacy` imports from:
   - `AstroApp/src/runtime/materializePyodideHostAssets.ts`
   - `AstroApp/src/runtime/bootstrap/ExpoAssetBundleTransport.ts`
   - `AstroApp/src/engine/resolveEngineArtifacts.ts`
3. Modern File API: `File` / `Directory` / `Paths` for read/write/materialize.
4. Clean Android rebuild + reinstall (in progress / results below).

**Not repaired (speculative):** science paths, WebView flags, Metro stubs — wait for post-repair stage FAIL.

---

## R-3-E — Re-run (fill after rebuild)

| Stage | Result |
|-------|--------|
| Native boot (no FilePermission FATAL) | **PASS** (confirmed on debug install) |
| Native boot (AnyTypeProvider) | **FAIL** → repair: align Expo packages / stranded `@expo/dom-webview` or mismatched expo-asset AAR against expo-modules-core 56 (class removed) |
| Launch App … render UI | _pending_ (JS never reached) |

**Android Runtime Status:** **PARTIAL** — first native crash cleared; second native ClassNotFound blocks all stages.

---

## R-3-F — Artifact Canonicalization

| Before | After |
|--------|-------|
| `dist/mobile/android/` + `dist/packages/android/` redundancy / stale APKs | **Canonical BUILD_GRAPH root:** `dist/artifacts/platforms/android/application_package/OraeAevara.{apk,aab}` (overwrite on rebuild) |
| Multiple package trees | REL may still stage **versioned** copies under `dist/packages/android/` for RC only; GRAPH registers only canonical |

Doc: `docs/publication/ANDROID_ARTIFACT_CANONICAL.md`

---

## R-3-G — Developer workflow

Doc: `docs/publication/ANDROID_DEV_WORKFLOW.md`  
(commands, expected stages, common failures including FilePermissionModule, verify HostBridge / RB / COSMOLOGY).

---

## Deliverables checklist

### Files created

- `AstroApp/src/runtime/stageLog.ts`
- `docs/publication/ANDROID_ARTIFACT_CANONICAL.md`
- `docs/publication/ANDROID_DEV_WORKFLOW.md`
- `docs/publication/R3_ANDROID_RUNTIME_VALIDATION.md` (this file)
- Stage / log captures under `dist/_r3_*.txt` (as produced)

### Files modified (runtime hosting only)

- Host bridge / Pyodide host / BackendProviderRelease / bootstrap / `_layout` (stage markers)
- `materializePyodideHostAssets.ts`, `ExpoAssetBundleTransport.ts`, `resolveEngineArtifacts.ts` (modern FS)
- `AstroApp/package.json` / lock (`expo-file-system` align)
- Rehearsal / BUILD_GRAPH registration paths for Android artifact canonical root
- `mobile_runtime/host/host.js` (stage emits)

### Confirmed bugs fixed

1. Stage instrumentation gap (R-2.5) — **fixed** (code).
2. Dual Android artifact trees — **canonicalized** (F).
3. `FilePermissionModule` ClassNotFound — **fixed** (aligned `expo-file-system@56.0.8` + modern File API; verified absent from post-fix logcat).

### Remaining bugs

1. `ClassNotFoundException: expo.modules.kotlin.types.AnyTypeProvider` at `AssetModule.definition` — Expo SDK 56 removed this class; stranded/mismatched native module bytecode still references it. Repair in progress (`expo install` align + `@expo/dom-webview@56.0.5` override + clean `installDebug`).
2. Release `assembleRelease` blocked by reanimated RelWithDebInfo / CMake dirty `.cxx` (separate from startup ClassNotFound).
3. Full `[Orae STAGE]` chain not yet observed on device.

### Provenance verification (expected unchanged)

Confirm after success via existing digest tooling:

| Artifact | Expectation |
|----------|-------------|
| Runtime Bundle | unchanged |
| Calendar | unchanged |
| COSMOLOGY | unchanged |
| UAEC | unchanged |
| Snapshot | unchanged |
| BUILD_GRAPH authority | unchanged |
| REL authority | unchanged |
| Witness digests | unchanged |
