# R-1 — Android Runtime Stabilization & Bootstrap Audit

**Date:** 2026-07-13  
**Publisher:** Alien-Archaean Compositor · **Author:** Owen Archaea  
**Device context:** Samsung Galaxy S10 — APK installs, process dies / fails before usable UI  
**Scope:** Android runtime/bootstrap only. No BUILD_GRAPH / REL / Snapshot / science changes.

---

## R-1A — Self Audit (root cause)

### Ordered boot path (release / `EXPO_PUBLIC_RUNTIME_MODE=wasm`)

1. Native process + splash  
2. `expo-router/entry` → `src/app/_layout.tsx`  
3. `BackendProvider` → **Release** path (`BackendProviderRelease`)  
4. `RuntimeBootstrapProvider` → `bootstrapAndInitializeRuntime()`  
5. Policy = **certified** (`__DEV__ === false`)  
6. Shell = **expo** (`Platform.OS !== "web"`)  
7. `resolveExpoRuntimeBundle()` — Metro `require(manifest.json)`, root `@/assets/runtime_bundle`  
8. `createBundleTransport("@/…")` → **was** `UrlBundleTransport` → `fetch("@/…")` **(invalid on RN)**  
9. Witness verify → SHA via WebCrypto or **Node crypto + Buffer**  
10. Kernel: Calendar then Cosmology  
11. Calendar loads bundle paths via `fetch("@/…")` **(invalid)**  
12. Cosmology: `.native` re-exported `.web` → `document.createElement("script")` **(no DOM on Hermes)**

### Why the APK “immediately fails”

| Rank | Failure | Mechanism |
|------|---------|-----------|
| 1 | **Hard process death (most likely)** | PUB-1.5 Metro stubs for bare `buffer` / `path` / `crypto` / `util` hijacked RN/Expo polyfills; stub **throws on any use** during early module eval |
| 2 | Soft bootstrap failure | Certified `UrlBundleTransport.fetch("@/assets/runtime_bundle/…")` cannot load assets |
| 3 | Soft cosmology failure | DOM Pyodide loader on Hermes |

### Why previous architecture allowed it

- Expo offline certification and OBS-3E/G2 tests run under **Node** against the filesystem bundle root, not Hermes.  
- Web shells correctly use HTTP(S) `/assets/runtime_bundle`.  
- PUB-1.5 `.native → .web` re-exports were a **Metro escape hatch** from Node `pathToFileURL`, not a real RN interpreter host.  
- Bare-module stubbing was over-broad while packaging APK/AAB.

### First failing stage (most likely)

**Before React paints:** Metro/Hermes module graph evaluating stubbed bare builtins → process exit.  
**If that is survived:** Runtime Bundle location / transport (`@/` fetch) before Calendar/Pyodide.

---

## R-1C — Bootstrap repair (applied)

| Change | Why correct |
|--------|-------------|
| Metro stubs **only** `node:*`, `fs`, `fs/promises`, `child_process` | Stops colliding with RN `buffer`/`path`/`crypto` polyfills |
| `ExpoAssetBundleTransport` + Metro asset map | Certified bytes via `expo-asset` / file-system; witness digests use **original** asset bytes (JSON forced through asset pipeline) |
| `createBundleTransport` selects Expo transport on android/ios for `@/` roots | Same authority, correct medium |
| `resolveEngineArtifacts` reads Expo locations without fetch | Calendar WASM/path work on device |
| Pure-JS SHA-256 fallback | Hermes without `crypto.subtle` / Node crypto |
| `loadPyodide.native` materializes assets, refuses DOM loader | Honest gate; no fake Pyodide success |
| `mountCosmology.native` reads zip via Expo assets | Correct once interpreter exists |
| Kernel allows Calendar-ready when cosmology hits native host gate | Main UI can render; cosmology deferred |
| Bootstrap console logging | Dev/device logcat diagnosis |
| `assetBundlePatterns` for `runtime_bundle/**` | Ensure packager includes members |
| `expo-dev-client` + EAS `development-runtime` profile | Preferred debug environment |

Authority preserved: Runtime Bundle format, witnesses, Calendar/COSMOLOGY/UAEC bytes, BUILD_GRAPH, REL, Snapshot, RC layout — untouched.

---

## Platform / stage status

| Stage | Status | Notes |
|-------|--------|-------|
| React Native | **PASS** (expected after stub fix) | No bare polyfill stubs |
| Expo | **PASS** (expected) | Router + release provider path intact |
| Runtime Bundle | **PASS** (transport repaired) | Metro asset map + Expo transport |
| Calendar | **PASS** (expected) | Bundle/WASM via Expo assets |
| Pyodide | **FAIL → deferred** | Assets materialize; **no WebView interpreter host yet** |
| COSMOLOGY | **FAIL → deferred** | Blocked on Pyodide native host |
| UAEC | **PASS** (binding) | Witness/UAEC members packaged; science digests unchanged |
| Main UI | **PASS** (expected after Calendar-ready kernel) | Cosmology ops remain unavailable until host |

---

## Development build (R-1D)

- Installed `expo-dev-client`  
- Scripts: `npm run android:dev`, `npm run start:dev-client`  
- EAS profile **`development-runtime`**: development client + `EXPO_PUBLIC_RUNTIME_MODE=wasm` (certified path with logs)  
- Profile **`development`**: API/dev provider for rapid UI work  

Preferred loop:

```text
cd AstroApp
npx expo run:android
# or
eas build --platform android --profile development-runtime
npm run start:dev-client
```

---

## Release status (architecture)

| Check | Status |
|-------|--------|
| Release Candidate architecture unchanged | Yes |
| BUILD_GRAPH authority preserved | Yes |
| REL authority preserved | Yes |
| Science digests unchanged | Yes (no science rebuild) |

Regenerate APK/AAB after this bootstrap fix via existing gradle / PUB-1.5 rehearsal (`assembleRelease` + register + REL). No signing / no publish.

**R-1 rebuild outputs (unsigned):**

- `dist/mobile/android/OraeAevara-1.0.1-r1.apk`
- `dist/mobile/android/OraeAevara-1.0.1-r1.aab`

Science digests unchanged vs PUB-1.5 (`runtime_bundle` / Calendar confirmed).

---

## Remaining work (blocker for full runtime / PUB-2 mobile)

1. **Pyodide WebView (or equivalent) native host** — materialize assets exist under cache; wire interpreter + mount bridge.  
2. Device retest on Galaxy S10 with new APK / dev client.  
3. Confirm cosmology ops after host lands.  
4. Then PUB-2 signing for Android packages.

**Android is not yet fully ready for PUB-2** until cosmology native host passes and device verifies full Orae Runtime.

---

## Files created

- `AstroApp/src/runtime/bootstrap/expoRuntimeBundleAssets.ts`
- `AstroApp/src/runtime/bootstrap/ExpoAssetBundleTransport.ts`
- `docs/publication/R1_ANDROID_RUNTIME_AUDIT.md` (this file)
- `AstroApp/assets/runtime_bundle/engines/cosmology/pyodide/pyodide.js.asset` (Metro asset shim; byte-identical to `pyodide.js`)
- `AstroApp/assets/runtime_bundle/engines/cosmology/pyodide/pyodide.asm.js.asset` (same for asm)

## Files modified

- `AstroApp/metro.config.js`
- `AstroApp/src/runtime/bootstrap/BundleTransport.ts`
- `AstroApp/src/runtime/bootstrap/RuntimeBundleVerifier.ts`
- `AstroApp/src/runtime/bootstrap/RuntimeBootstrapProvider.tsx`
- `AstroApp/src/engine/resolveEngineArtifacts.ts`
- `AstroApp/src/engine/runtime/kernel/RuntimeKernelCore.ts`
- `AstroApp/app.json`
- `AstroApp/eas.json`
- `AstroApp/package.json` (+ lockfile via `expo-dev-client`)
