# Android Developer Workflow (R-3G)

**Filter logcat for stage markers:**

```bash
adb logcat | findstr /C:"[Orae STAGE]"
```

Or Metro console: look for `[Orae STAGE] PASS|FAIL|BEGIN …`

## Preferred commands

### Development client (hot reload, stack traces)

```bash
# Terminal A — emulator (if needed)
emulator -avd Medium_Phone_API_36.0

# Terminal B — native install + Metro
cd AstroApp
set EXPO_PUBLIC_RUNTIME_MODE=wasm
set EXPO_NO_DOTENV=1
npx expo run:android
```

Alternate after native binary exists:

```bash
cd AstroApp
npm run start:dev-client
```

### Release APK rehearse (no signing)

```bash
cd AstroApp/android
set GRADLE_USER_HOME=C:\g\oa
set EXPO_PUBLIC_RUNTIME_MODE=wasm
gradlew.bat assembleRelease bundleRelease --no-daemon

poetry run python scripts/build/build_android_release.py ^
  --apk AstroApp/android/app/build/outputs/apk/release/app-release.apk ^
  --aab AstroApp/android/app/build/outputs/bundle/release/app-release.aab ^
  --architecture multi
```

Canonical outputs overwrite:

`dist/artifacts/platforms/android/application_package/OraeAevara.apk`  
`dist/artifacts/platforms/android/application_package/OraeAevara.aab`

REL then stages versioned copies into `dist/packages/android/` for the Release Candidate only.

## Expected lifecycle (R-2.5)

```text
PASS Launch App
PASS BackendProviderRelease
BEGIN assets materialized
PASS assets materialized
PASS HostBridge mounted
PASS WebView created
PASS host.html loaded
PASS host.js executed
BEGIN Runtime bootstrap
BEGIN loadPyodide()
PASS host.init
PASS loadPyodide()
PASS Python ready
PASS Runtime Bundle mounted
PASS COSMOLOGY imported
PASS heartbeat
PASS Runtime bootstrap
PASS render UI
```

Optional after UI:

```text
PASS run cosmology.state(t)
PASS return result
```

## Common failures

| Stage FAIL | Likely cause |
|------------|--------------|
| *(no stages at all; FATAL before JS)* | Stale native `expo-file-system` / `FilePermissionModule` ClassNotFound — align with `npx expo install expo-file-system`, clean rebuild; use modern `File`/`Directory`/`Paths` (not `/legacy`) |
| assets materialized | Runtime Bundle not staged / Metro asset map |
| WebView created | react-native-webview / native rebuild needed |
| host.js executed | host.html file:// / host.js asset package |
| loadPyodide() | file:// indexURL, WebView file access flags |
| Runtime Bundle mounted | cosmology zip fetch from file:// |
| COSMOLOGY imported | VFS mount / import CosmologyAPI |
| Runtime bootstrap | Calendar WASM / witness verify |

## How to verify HostBridge

1. Filter `[Orae STAGE] PASS HostBridge mounted`
2. Confirm `host.ping` → `PASS heartbeat`
3. After recover, generation bump remounts WebView

## How to verify Runtime Bundle

1. Stage markers for assets + Runtime Bundle mounted
2. Science digests unchanged (Calendar / COSMOLOGY / UAEC / RB)

## How to verify COSMOLOGY

1. `PASS COSMOLOGY imported`
2. Trigger observatory cosmology panel / HostBridge.executeCosmology
3. Expect `PASS run cosmology.state(t)` + `PASS return result`
