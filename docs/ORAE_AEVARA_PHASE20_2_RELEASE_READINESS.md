# Orae Aevara — Phase 20.2 Release Readiness Report

**Date:** 2026-06-25  
**Phase tag:** 20.2  
**Audit type:** Packaging & distribution readiness (read-only)  
**Certified artifact:** `calendar_v1-1-1`  
**Product:** Orae Aevara v1

---

## Executive summary

Orae Aevara can be **run locally** as a developer-style client–server install using the certified artifact, without rebuilding artifacts or running calendar indexers. It is **not yet ready** for standalone Android APK, desktop packaging, or public beta distribution without additional packaging work.

**Phase 20.3 recommendation:** Focus on distribution plumbing (EAS/Android config, API hosting strategy, production env injection) before public beta.

---

## Task 2 — Clean runtime audit

### Can a user install and launch?

| Step | Calendar | Observatory | Notes |
|------|----------|-------------|-------|
| Install frontend deps | Yes | Yes | `npm install` in `AstroApp/` |
| Install backend deps | Yes | Yes | `poetry install --with api` |
| Launch without rebuilding artifact | **Yes** | **Yes** | Pre-built `calendar_v1-1-1` on disk |
| Launch without certification | **Yes** | **Yes** | Tests not required at runtime |
| Launch without calendar indexers | **Yes** | N/A | Artifact JSON-only load |
| Launch without SWAS generation | **Yes** | N/A | Frozen `swas_snapshot.json` |
| Launch without projection builders | **Yes** | N/A | Precomputed `month_panels/` |
| Use Calendar tab | **Yes** | — | Requires API + artifact bundle |
| Use Observatory tab | — | **Yes** | Requires API + live CosmicEngine |

### Calendar artifact runtime path (verified)

With `ORACLE_CALENDAR_MODE=artifact` and `load_cache_from_graphs` patched to forbid execution:

```
artifact_id=calendar_v1-1-1
registry_current=calendar_v1-1-1
mode=artifact
panel_zw=0
registry_mode=artifact
STARTUP_VERIFICATION_PASS
```

**Conclusion:** Calendar does not invoke live calendar generation at startup in artifact mode.

### Observatory runtime path

Observatory **intentionally** uses live cosmology computation (`CosmicEngine`, VSOP87, ELP coefficients from `DATA/reference/elp82b/`). This is **not** artifact-backed and does **not** require calendar indexers, but **does** require:

- Python API process running
- `DATA/reference/elp82b/` coefficient files on disk
- In-process ephemeris math per `/cosmology/live` request

### User-facing install gaps

| Gap | Severity |
|-----|----------|
| Two-process startup (API + Expo) | High for non-developers |
| No installer / launcher script | High |
| `.env` LAN IP not portable | Medium |
| Frontend cannot function offline without API | High |

---

## Task 4 — Android APK readiness

### Verdict: **BLOCKED**

| Requirement | Status |
|-------------|--------|
| `eas.json` / EAS project | **Missing** |
| `android.package` / `applicationId` | **Missing** from `app.json` |
| `android/` native project | **Missing** (no `expo prebuild` committed) |
| Release signing keystore config | **Missing** |
| APK/AAB build script in `package.json` | **Missing** |
| API URL for physical devices | **Manual** `.env` LAN configuration |
| Phase 20.1 icon on Android adaptive | **Present** |
| HTTP cleartext for dev API | **Enabled** (`usesCleartextTraffic: true`) |

### Precise blockers

1. No EAS Build or local Gradle pipeline configured
2. No Android application ID declared
3. Client–server split: APK alone is insufficient without reachable API
4. No production HTTPS API endpoint configured for release builds
5. iOS/Android store metadata, versioning, and signing not established

**Partial readiness:** Expo app structure, adaptive icons, and dev-on-device flow via Expo Go work today.

---

## Task 5 — Windows desktop readiness

### Verdict: **BLOCKED** (standalone desktop); **PARTIAL** (browser + local API)

| Approach | Status |
|----------|--------|
| Expo web dev (`localhost:8081`) | **Works** with local API |
| `npx expo export -p web` static build | **Feasible** — not scripted in repo |
| Electron wrapper | **Not present** |
| Tauri wrapper | **Not present** |
| Embedded Python API in desktop shell | **Not present** |
| Windows installer (.msi / MSIX) | **Not present** |
| Single double-click launcher | **Not present** |

### Feasibility notes

- **Short term:** Web export + batch script to start Uvicorn is viable for internal desktop use
- **Medium term:** Electron/Tauri shell loading static web build + spawning Python sidecar
- **Blocker:** No desktop packaging work has been started

---

## Task 6 — Startup verification

| Check | Result |
|-------|--------|
| Calendar loads in artifact mode | **PASS** |
| Observatory loads (requires live API) | **PASS** (verified in prior HTTP smoke; requires running server) |
| No `load_cache_from_graphs` at calendar startup | **PASS** (patched verification) |
| Runtime artifact = `calendar_v1-1-1` | **PASS** |
| Registry `current` = `calendar_v1-1-1` | **PASS** |
| AST resolution via shared calendar service | **PASS** |

---

## Task 7 — Release readiness verdicts

### A. Ready for local packaging — **YES (with caveats)**

**Reasons:**

- Certified artifact `calendar_v1-1-1` present and promoted
- `SETTINGS.mode=artifact` configured
- Phase 20.1 icon assets integrated
- Documented two-terminal startup works
- Calendar runs without artifact rebuild or indexer execution

**Caveats:**

- Manual API URL configuration for non-localhost clients
- Two separate processes required
- No single-click launcher

---

### B. Ready for Android APK — **NO (BLOCKED)**

**Reasons:**

- No `eas.json`, no `applicationId`, no native Android project
- No release build pipeline or signing
- APK without hosted/embedded API is non-functional for end users
- Dev-only HTTP cleartext configuration

---

### C. Ready for desktop packaging — **NO (BLOCKED)**

**Reasons:**

- No Electron/Tauri/desktop shell
- No Windows installer
- Web export not integrated into distribution workflow
- API still external Python process

**Partial:** Expo web + local API usable in browser on Windows.

---

### D. Ready for public beta — **NO (BLOCKED)**

**Reasons:**

- All Android and desktop blockers above
- No production API hosting strategy
- Client–server coupling exposed to end users
- Developer `.env` with machine-specific LAN IP
- No crash reporting, update channel, or store listing assets
- Observatory requires live backend with `DATA/` ephemeris files

---

### E. Overall status — **PARTIALLY READY**

The **certified calendar artifact system** is release-quality for runtime use. The **product distribution layer** is not.

| Layer | Status |
|-------|--------|
| Artifact runtime | **Ready** |
| Calendar certification | **Ready** (57/57 targeted tests in 18D.7A) |
| UI productization (19.1) | **Ready** |
| App icon (20.1) | **Ready** (Android/web; iOS icon path legacy) |
| Packaging / distribution | **Not ready** |

---

## Phase 20.3 recommended focus

1. **Distribution strategy decision:** hosted API vs embedded sidecar vs offline cosmology scope reduction
2. **Android:** add `eas.json`, `applicationId`, EAS build profile, production API URL
3. **Desktop:** script `expo export -p web` + API launcher; evaluate Tauri/Electron
4. **iOS icon:** point `ios.icon` to Phase 20.1 master or regenerated `expo.icon`
5. **Unified launcher:** single script starting API (artifact mode) + Expo/web
6. **Production env:** remove hardcoded LAN IP from committed `.env`; document `.env.example`

---

## Audit rules compliance

| Rule | Compliance |
|------|------------|
| No runtime behavior changes | ✓ Audit only |
| No artifact modifications | ✓ |
| No artifact regeneration | ✓ |
| No UI changes | ✓ |
| No certification test changes | ✓ |

---

## Related documents

- [Packaging inventory](ORAE_AEVARA_PACKAGING_INVENTORY.md)
- [Build pipeline](ORAE_AEVARA_BUILD_PIPELINE.md)
- [Calendar Phase 18D.7A](CALENDAR_PHASE18D7A_RELEASE_READINESS.md)
