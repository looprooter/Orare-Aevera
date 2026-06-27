# Orae Aevara — Packaging Inventory (Phase 20.2)

**Date:** 2026-06-25  
**Product:** Orae Aevara v1  
**Certified artifact:** `calendar_v1-1-1`  
**Runtime mode:** `artifact`

---

## Architecture summary

Orae Aevara is a **client–server** application today:

```
┌─────────────────────┐         HTTP (JSON)         ┌──────────────────────────┐
│  AstroApp (Expo)    │  ◄──────────────────────►  │  api/server.py (FastAPI) │
│  React Native / Web │                            │  CosmicEngine + Calendar │
└─────────────────────┘                            └──────────────────────────┘
```

The mobile/web UI does **not** embed the Python engine or calendar artifact. A backend process must be reachable at `EXPO_PUBLIC_COSMIC_API_URL`.

---

## 1. Required artifact files

**Canonical bundle:** `CALENDAR/models/artifacts/calendar_v1-1-1/`

| File / directory | Required | Purpose |
|------------------|----------|---------|
| `manifest.json` | Yes | Identity, format version, purity flag, counts |
| `registry.json` | Yes | Frozen registry summary (18D.3 purity) |
| `temporal_index.json` | Yes | Frozen temporal lookups + embedded event graphs |
| `swas_snapshot.json` | Yes | Frozen SWAS compile reference |
| `index.json` | Yes | Panel file index |
| `month_panels/*.json` | Yes | 444 precomputed month panels (`0000`–`0443`) |

**Registry pointer:** `CALENDAR/models/artifacts/registry.json`

```json
{
  "current": "calendar_v1-1-1",
  "artifacts": ["calendar_v1-1-12", "calendar_v1-1-1"]
}
```

**Approximate bundle size:** ~17 MB (449 files including panels).

**Not required at runtime (legacy, retained on disk):** `calendar_v1-1-12/` — inactive unless explicitly selected.

---

## 2. Required configuration files

### Backend (Python)

| File | Required | Notes |
|------|----------|-------|
| `CALENDAR/config/calendar_settings.py` | Yes | `SETTINGS.mode="artifact"`, lineage `calendar_v1-1-1` |
| `CALENDAR/models/artifacts/registry.json` | Yes | Active artifact pointer |
| `CALENDAR/events/graphs/registry.json` | Yes | `current: event_graph_v1-1` (build-time lineage; artifact embeds graphs in `temporal_index.json`) |
| `pyproject.toml` + `poetry.lock` | Yes | Dependency lockfile |
| `poetry.toml` (if present) | Optional | Poetry config |

### Frontend (Expo)

| File | Required | Notes |
|------|----------|-------|
| `AstroApp/app.json` | Yes | Product name, icons, splash, Android adaptive icon |
| `AstroApp/app.config.js` | Yes | Injects `EXPO_PUBLIC_COSMIC_API_URL` into Expo `extra` |
| `AstroApp/package.json` + `package-lock.json` | Yes | Node dependencies |
| `AstroApp/.env` | Yes (dev/device) | API base URL for non-localhost clients |
| `AstroApp/tsconfig.json` | Yes | TypeScript paths |

### Environment variables

| Variable | Layer | Required | Purpose |
|----------|-------|----------|---------|
| `ORACLE_CALENDAR_MODE` | Backend | **Strongly recommended** | Set to `artifact` before API import. `SETTINGS.mode` is also `artifact` but env is authoritative when set. |
| `EXPO_PUBLIC_COSMIC_API_URL` | Frontend | **Yes (device/LAN)** | API base URL baked at Expo build/start time |
| `ORACLE_OBSERVATORY_LIVE` | Backend | No | Optional live Horizons health check |

**Default API URL behavior** (`AstroApp/src/lib/cosmicApi.ts`):

- Env / Expo `extra` → used if set
- Android emulator fallback: `http://10.0.2.2:8000`
- Otherwise: `http://localhost:8000`

---

## 3. Required Expo assets (Phase 20.1)

**Directory:** `AstroApp/assets/images/`

| Asset | Required | Use |
|-------|----------|-----|
| `icon.png` | Yes | Master app icon (1024×1024) |
| `android-icon-foreground.png` | Yes | Android adaptive foreground |
| `android-icon-background.png` | Yes | Android adaptive background |
| `android-icon-monochrome.png` | Yes | Android themed icon |
| `favicon.png` | Yes | Web favicon |
| `splash-icon.png` | Yes | Splash screen image |
| `assets/expo.icon/` | iOS only | iOS icon bundle (still references legacy Expo icon set) |

---

## 4. Required backend runtime data (Observatory / Cosmology)

Calendar in artifact mode loads **only** the frozen bundle above.

Observatory (`/cosmology/live`) uses **live** `CosmicEngine` computation and requires:

| Path | Required | Purpose |
|------|----------|---------|
| `COSMOLOGY/` | Yes | Engine, ephemeris, output pipeline |
| `DATA/reference/elp82b/ELP1`–`ELP36` | Yes | Lunar ELP series coefficients |
| `DATA/` (other) | Partial | Validation/horizons JSON used by observatory audits, not primary UI path |
| `CALENDAR/` Python package | Yes | Imported for calendar routes and AST resolution |
| `api/server.py` | Yes | HTTP entrypoint |

**Not required for Calendar artifact reads:**

- Running indexers
- `load_cache_from_graphs`
- SWAS reconciler execution
- Projection builders at request time
- `CALENDAR/events/graphs/*.json` at runtime (embedded in artifact `temporal_index.json`)

**Still required for Observatory:**

- VSOP87 + ELP live ephemeris math (in-process, not artifact-backed)

---

## 5. Required backend services

| Service | Command | Port (default) |
|---------|---------|----------------|
| FastAPI + Uvicorn | `poetry run uvicorn api.server:app --host 0.0.0.0 --port 8000` | 8000 |
| Alternative | `poetry run python -m api.server` (if `__main__` configured) | 8000 |

**Python setup:**

```bash
poetry install --with api
```

**API dependency group:** `fastapi`, `uvicorn[standard]` (see `pyproject.toml`).

---

## 6. Required frontend services

| Service | Command | Port (default) |
|---------|---------|----------------|
| Expo dev | `cd AstroApp && npm install && npx expo start` | Metro 8081 |
| Expo web | `npx expo start --web` | 8081 |

---

## 7. Startup scripts (current)

| Script / command | Role |
|------------------|------|
| `poetry run uvicorn api.server:app --host 0.0.0.0 --port 8000` | Production-like API server |
| `AstroApp/package.json` → `"api"` | `cd .. && poetry run python -m api.server` |
| `AstroApp/package.json` → `"start"` | `expo start` |
| `scripts/build_calendar_artifact.py` | **Build-time only** — not needed for end-user install |
| `scripts/promote_calendar_artifact.py` | **Ops only** — not needed for end-user install |
| `scripts/generate_orae_aevara_icon.py` | **Build-time only** |

**No unified installer or single startup script exists today.**

---

## 8. Minimum fresh-install checklist

### Backend host

1. Clone repository
2. `poetry install --with api`
3. Verify `calendar_v1-1-1/` bundle present (6 root JSON files + 444 panels)
4. Verify `registry.json` → `current: calendar_v1-1-1`
5. Set `ORACLE_CALENDAR_MODE=artifact` (or confirm `SETTINGS.mode=artifact`)
6. Start Uvicorn on `0.0.0.0:8000`

### Client host

1. `cd AstroApp && npm install`
2. Set `EXPO_PUBLIC_COSMIC_API_URL` to reachable API URL
3. `npx expo start` (dev) or build static/native binary (see build pipeline doc)

---

## 9. Known packaging gaps (inventory-level)

| Gap | Impact |
|-----|--------|
| No single distributable bundle | User must run Python API separately |
| `.env` contains developer LAN IP | Not portable across machines |
| Live calendar Python modules still importable | Disk footprint / import graph; no runtime execution in artifact mode |
| iOS icon still points to `assets/expo.icon` | May not use Phase 20.1 JWST icon on iOS until updated |
| No `eas.json` / Android `applicationId` | Blocks store/APK pipeline |

---

## Related documents

- [Build pipeline](ORAE_AEVARA_BUILD_PIPELINE.md)
- [Phase 20.2 release readiness](ORAE_AEVARA_PHASE20_2_RELEASE_READINESS.md)
- [Phase 18D.7A release readiness](CALENDAR_PHASE18D7A_RELEASE_READINESS.md)
