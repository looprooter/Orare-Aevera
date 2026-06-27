# Orae Aevara — Build Pipeline (Phase 20.2)

**Date:** 2026-06-25  
**Product:** Orae Aevara v1

---

## Stack overview

| Layer | Technology | Entry |
|-------|------------|-------|
| Frontend | Expo SDK 56, React Native 0.85, React 19, expo-router | `AstroApp/` |
| Backend | FastAPI, Uvicorn, Python ≥3.10 | `api/server.py` |
| Calendar runtime | Certified artifact `calendar_v1-1-1` | `CALENDAR/runtime/get_calendar_api()` |
| Cosmology runtime | Live `CosmicEngine` + VSOP87/ELP | `COSMOLOGY/` |

---

## Frontend — Expo / React Native

### Development commands

| Command | Location | Purpose |
|---------|----------|---------|
| `npm install` | `AstroApp/` | Install Node dependencies |
| `npm start` / `npx expo start` | `AstroApp/` | Metro bundler + dev client |
| `npm run web` / `npx expo start --web` | `AstroApp/` | Web dev target |
| `npm run android` | `AstroApp/` | Android emulator via Expo Go |
| `npm run ios` | `AstroApp/` | iOS simulator via Expo Go |
| `npm run api` | `AstroApp/` | Starts backend from repo root |

### Release / export commands (documented, not configured)

| Command | Status | Notes |
|---------|--------|-------|
| `npx expo export --platform web` | **Available** | Static web export (`app.json` → `web.output: "static"`) |
| `npx expo prebuild` | **Not run / no native dirs** | Would generate `android/` and `ios/` |
| `eas build --platform android` | **Not configured** | No `eas.json` in repository |
| `eas build --platform ios` | **Not configured** | No `eas.json` |
| `npx expo run:android` | **Blocked** | Requires `expo prebuild` + Android SDK |
| `npx expo run:ios` | **Blocked** | Requires `expo prebuild` + Xcode |

### Frontend build configuration

| Setting | Value |
|---------|-------|
| Product name | `Orae Aevara` (`app.json`) |
| Slug | `AstroApp` |
| Version | `1.0.0` |
| Scheme | `astroapp` |
| User interface style | `dark` |
| Web output | `static` |
| App icon | `./assets/images/icon.png` |
| Android adaptive icon | Phase 20.1 JWST assets, `#040406` background |
| iOS icon | `./assets/expo.icon` (legacy — not yet swapped to Phase 20.1 master) |

### Environment injection

`app.config.js` exposes:

```javascript
extra: { cosmicApiUrl: process.env.EXPO_PUBLIC_COSMIC_API_URL ?? null }
```

Rebuild/restart Metro after `.env` changes.

---

## Backend — FastAPI / Uvicorn

### Development commands

| Command | Purpose |
|---------|---------|
| `poetry install --with api` | Install Python + API deps |
| `poetry run uvicorn api.server:app --host 0.0.0.0 --port 8000` | Recommended dev server |
| `poetry run uvicorn api.server:app --reload` | Hot reload (dev) |

### Artifact-mode server

```bash
export ORACLE_CALENDAR_MODE=artifact   # Windows: $env:ORACLE_CALENDAR_MODE='artifact'
poetry run uvicorn api.server:app --host 0.0.0.0 --port 8000
```

`SETTINGS.mode` is already `artifact` in `calendar_settings.py`; env var remains the explicit packaging contract.

### API surface used by UI

| Endpoint | Consumer |
|----------|----------|
| `GET /cosmology/live` | Observatory tab |
| `GET /cosmology/metadata/fields` | Observatory field tooltips |
| `GET /calendar/now` | Calendar tab initial load |
| `GET /calendar/month` | Calendar month panels |
| `GET /calendar/navigate/month` | Calendar navigation |
| `GET /calendar/registry` | Calendar year/month selectors |
| `GET /calendar/snapshot` | Calendar snapshot reads |
| `GET /calendar/range` | Calendar range queries |
| `GET /health` | Health check |

### Release backend commands (not implemented)

| Target | Status |
|--------|--------|
| PyInstaller / cx_Freeze bundle | **Not present** |
| Docker image | **Not present** |
| systemd service unit | **Not present** |
| Windows service installer | **Not present** |

---

## Artifact build pipeline (ops — not end-user)

| Command | Purpose |
|---------|---------|
| `poetry run python scripts/build_calendar_artifact.py --artifact-id calendar_v1-1-1` | Compile frozen bundle from live engine |
| `poetry run python scripts/promote_calendar_artifact.py calendar_v1-1-1` | Set registry `current` pointer |

**End-user installs must not run these.** Certified `calendar_v1-1-1` is pre-shipped.

---

## Certification pipeline (CI — not end-user)

```bash
poetry run python -m pytest \
  tests/test_calendar_phase14_artifact_certification.py \
  tests/test_calendar_phase18d3_artifact_purity.py \
  tests/test_calendar_phase18d4_ast_boundary.py \
  tests/test_calendar_phase18d5b_calendar_service.py \
  -q
```

End-user runtime does **not** require running certification.

---

## Platform-specific notes

### Web

- **Dev:** `npx expo start --web` → `http://localhost:8081`
- **Static export:** `npx expo export -p web` → output directory (typically `dist/`)
- **Still requires** running API server unless URL points to hosted backend

### Android

- **Dev:** Expo Go + `EXPO_PUBLIC_COSMIC_API_URL` LAN IP
- **APK:** No `eas.json`, no `android.package`, no `expo prebuild` output
- **`usesCleartextTraffic: true`** — allows HTTP to local API (required for current dev URL scheme)

### iOS

- **Dev:** Expo Go with LAN API URL
- **Store build:** Not configured; iOS icon path still legacy `expo.icon`

### Windows desktop

- **Expo web** in browser: works today with local API
- **Electron:** not in repository
- **Tauri:** not in repository
- **Standalone desktop binary:** not implemented

---

## Recommended Phase 20.3 build targets (out of scope for 20.2)

1. `eas.json` + Android `applicationId` + release signing
2. Hosted API or embedded Python sidecar
3. iOS icon migration to Phase 20.1 master
4. Production `EXPO_PUBLIC_COSMIC_API_URL` injection per build profile
5. Optional Docker image for API + artifact volume

---

## Related documents

- [Packaging inventory](ORAE_AEVARA_PACKAGING_INVENTORY.md)
- [Phase 20.2 release readiness](ORAE_AEVARA_PHASE20_2_RELEASE_READINESS.md)
