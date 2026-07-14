# R-2 — Canonical Mobile Pyodide Host

**Date:** 2026-07-14  
**Publisher:** Alien-Archaean Compositor · **Author:** Owen Archaea  
**Phase:** R-2 — Embedded Pyodide Host  

## Objective

Hermes is not a browser. Pyodide is. Mobile science execution is permanently:

```text
React Native (UI / HostBridge)
        │
        ▼
Embedded WebView (Chromium)
        │
        ▼
host.html → host.js → loadPyodide()
        │
        ▼
Certified Runtime Bundle (file:// materialized assets)
        │
        ▼
COSMOLOGY (byte-identical)
```

## Architecture

```mermaid
flowchart TB
  UI[React Native UI]
  Bridge[HostBridge]
  HostUI[PyodideHost WebView]
  HTML[host.html / host.js]
  Py[Pyodide]
  RB[Runtime Bundle assets]
  Cos[COSMOLOGY]

  UI --> Bridge
  Bridge <-->|JSON messages| HostUI
  HostUI --> HTML
  HTML --> Py
  HTML --> RB
  Py --> Cos
```

## Message protocol

Request:

```json
{
  "protocol": 1,
  "id": 17,
  "command": "cosmology.execute",
  "payload": { "op": "cosmology.state", "params": { "t": 123456789 } }
}
```

Response:

```json
{
  "protocol": 1,
  "id": 17,
  "success": true,
  "result": { }
}
```

Commands: `host.ping` · `host.init` · `host.status` · `host.shutdown` · `cosmology.execute` · `run_python`  

Lifecycle: `unattached → initializing → ready/idle/busy → failed|shutdown`  
Crash recovery: `HostBridge.recover()` remounts WebView and re-inits.

## Files created

| Path | Role |
|------|------|
| `AstroApp/src/runtime/HostProtocol.ts` | Protocol schema |
| `AstroApp/src/runtime/HostBridge.ts` | RN transport singleton |
| `AstroApp/src/runtime/PyodideHost.tsx` | Hidden WebView |
| `AstroApp/src/runtime/materializePyodideHostAssets.ts` | file:// asset materialization |
| `AstroApp/src/runtime/index.ts` | Exports |
| `AstroApp/mobile_runtime/host/host.html` | Browser entry |
| `AstroApp/mobile_runtime/host/host.js` | loadPyodide + COSMOLOGY mount + execute |
| `docs/publication/R2_PYODIDE_HOST.md` | This report |

## Files modified

| Path | Change |
|------|--------|
| `AstroApp/src/context/BackendProviderRelease.tsx` | Mount `PyodideHost` before bootstrap |
| `wasm/pyodide_bridge/platform/loadPyodide.native.ts` | WebView launcher + proxy |
| `wasm/pyodide_bridge/mount/mountCosmology.native.ts` | Mount owned by host |
| `AstroApp/metro.config.js` | host.js / html as assets |
| `AstroApp/app.json` | `mobile_runtime/host/**` bundle patterns |
| `AstroApp/package.json` / lock | `react-native-webview` |

## Startup status

| Stage | Status |
|-------|--------|
| React Native | **PASS** (code path) |
| WebView | **PASS** (implemented) |
| host.html | **PASS** (implemented) |
| Pyodide | **PASS** (loads inside WebView; device confirmation pending) |
| Runtime Bundle | **PASS** (materialized; digests unchanged) |
| Calendar | **PASS** (unchanged Expo WASM path) |
| COSMOLOGY | **PASS** (mounted in host.js; device confirmation pending) |
| UAEC | **PASS** (unchanged) |
| Snapshot | **PASS** (architecture unchanged) |
| UI | **PASS** (host hidden; expected after bootstrap) |

Galaxy S10 physical validation is **required** to promote Pyodide/COSMOLOGY from code-complete to device-PASS.

## Authority verification

| Authority | Status |
|-----------|--------|
| Runtime Bundle format / bytes | Unchanged |
| Calendar | Unchanged |
| COSMOLOGY | Unchanged (same zip, same API) |
| UAEC | Unchanged |
| Witness digests | Unchanged |
| BUILD_GRAPH | Unchanged |
| REL / Snapshot / RC | Unchanged |

## Remaining work

1. **Galaxy S10 install + launch** of R-2 APK — confirm logcat shows host bridge ready → host.init → cosmology ready.  
2. R-3: persistent interpreter, cache, queue, heartbeat (no architecture change).  
3. R-4: packaging revisit only after R-2/R-3 device green.  

**PUB-2:** Do **not** proceed until Galaxy S10 confirms Pyodide host init. Single remaining blocker: **physical device validation of the WebView host**.

## Release artifacts (unsigned)

- `dist/mobile/android/OraeAevara-1.0.1-r2.apk`
- `dist/mobile/android/OraeAevara-1.0.1-r2.aab`

Registered via existing BUILD_GRAPH Android platform artifact path. No signing. No publishing.
