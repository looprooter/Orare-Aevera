# Orae Aevara — Phase 20.5 Static Frontend Packaging

**Status:** Complete  
**Scope:** Packaging only — no calendar, cosmology, API contract, or certification changes.

---

## Objective

Replace the Expo development runtime with a production static web export served by the existing FastAPI backend. End-user runtime no longer requires Node.js, Metro, or `npx expo start`.

---

## Architecture (runtime)

```
Orae Aevara Launcher
        │
        ▼
System browser  ←── http://127.0.0.1:8000/observatory
        │
        ▼
Static Frontend (frontend/dist/)
        │
        HTTP (same origin)
        ▼
FastAPI (api/server.py)
        │
        ├── Calendar Artifact (calendar_v1-1-1, artifact mode)
        └── Cosmology Engine
```

| Layer | Technology | Notes |
|-------|------------|-------|
| Launcher | `scripts/orae_aevara_launcher.py` | Validates artifact + static export; starts uvicorn |
| UI host | FastAPI `api/static_ui.py` | Enabled via `ORAE_STATIC_FRONTEND_DIR` |
| UI assets | `frontend/dist/` | Expo `expo export -p web` output |
| API | Unchanged | `/health`, calendar, observatory routes |

---

## Developer vs end-user toolchain

| Role | Python | Poetry | Node/npm | Static export |
|------|--------|--------|----------|---------------|
| **End user** | Required | Required | **Not required** | Pre-built in `frontend/dist/` |
| **UI developer** | Required | Required | Required | Rebuild via `scripts/build_static_frontend.py` |

---

## Static export

**Build command:**

```bash
EXPO_PUBLIC_COSMIC_API_URL=http://127.0.0.1:8000 \
  poetry run python scripts/build_static_frontend.py
```

**Output directory:** `frontend/dist/`

| File / path | Purpose |
|-------------|---------|
| `index.html` | Root route (redirects to Observatory) |
| `observatory.html` | Observatory tab |
| `calendar.html` | Calendar tab |
| `_expo/static/js/web/entry-*.js` | Application bundle |
| `favicon.ico` | Copied from AstroApp assets at build time |

The API URL is baked into the JS bundle at **build time** via `EXPO_PUBLIC_COSMIC_API_URL`, matching prior Expo behavior. The launcher provides `http://127.0.0.1:8000` for desktop use.

---

## FastAPI static UI mount

`api/static_ui.py` registers when `ORAE_STATIC_FRONTEND_DIR` points to a valid export:

- `GET /` → `index.html`
- `GET /observatory` → `observatory.html`
- `GET /calendar` → `calendar.html`
- `GET /favicon.ico` → favicon from export
- `/_expo/*` → JS/CSS/assets

API routes are registered **before** the static mount and retain precedence (`/health`, `/calendar/...`, observatory API paths, etc.).

---

## Launcher changes (Phase 20.3 → 20.5)

| Before | After |
|--------|-------|
| Start uvicorn + `npx expo start --web` | Start uvicorn with `ORAE_STATIC_FRONTEND_DIR` |
| Validate Node/npm/npx | Validate `frontend/dist/*.html` |
| UI at `http://localhost:8081` | UI at `http://127.0.0.1:8000/observatory` |
| Track `api_pid` + `expo_pid` | Track `api_pid` only |

---

## Runtime verification

**Date:** 2026-06-01  
**Method:** `poetry run python scripts/verify_static_runtime.py` against uvicorn with `ORAE_STATIC_FRONTEND_DIR` set.

| Check | Result |
|-------|--------|
| `GET /health` | 200 — `{"status":"ok","version":"3.0.0"}` |
| `GET /observatory` | 200 — static HTML (~29 KB) |
| `GET /calendar` | 200 — static HTML (~27 KB) |
| `GET /calendar/now` | 200 — artifact calendar payload |
| `GET /cosmology/live` | 200 — live cosmology payload |
| Launcher `validate` | Pass (no Node required) |
| Unit tests | `test_orae_aevara_launcher`, `test_static_ui` — 4 passed |

**Not used at runtime:** Metro, Expo dev server, `npm start`, `npx expo start`.

**API URL in bundle:** `EXPO_PUBLIC_COSMIC_API_URL=http://127.0.0.1:8000` (verified in `frontend/dist/_expo/static/js/web/entry-*.js`).

---

## Explicit non-goals (deferred to Phase 20.6)

- Embedded Python distribution
- Single-file executable bundling
- Electron / Tauri
- Changes to certification, artifact loading, or API semantics

---

## Related files

| Path | Change |
|------|--------|
| `frontend/dist/` | Production static export |
| `api/static_ui.py` | New — static mount |
| `api/server.py` | Calls `mount_static_ui(app)` at module end |
| `scripts/build_static_frontend.py` | New — developer build |
| `scripts/orae_aevara_launcher.py` | Static UI runtime |
| `runtime_manifest.json` | Updated toolchain |
| `README_FIRST_RUN.md` | Updated user guide |
