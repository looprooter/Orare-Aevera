# Orae Aevara — First Run Guide

Welcome to **Orae Aevara v1.0.1**, a deterministic astronomy, calendar, and observatory application.

This guide assumes you have never used this repository before.

---

## What you are running

Orae Aevara is a **Python API** plus a **pre-built static web UI**:

| Component | Role |
|-----------|------|
| **Python API (FastAPI)** | Cosmology engine + certified calendar artifact (`calendar_v1-1-1`) + static frontend host |
| **Static frontend** | Observatory and Calendar tabs in your system browser |

The unified launcher starts the API (which serves the UI) and opens your browser.

```
Launcher → FastAPI (127.0.0.1:8000) → Static UI + Calendar Artifact + Cosmology
```

**No Expo, Metro, or Node.js is required at runtime.**

---

## Prerequisites (end users)

| Tool | Minimum | Install |
|------|---------|---------|
| **Python** | 3.10+ | https://www.python.org/downloads/ |
| **Poetry** | 1.2+ | https://python-poetry.org/docs/#installation |

The release includes a production web export at `frontend/dist/`. You do **not** need Node.js unless you are rebuilding the UI from source.

---

## Installation (one time)

### 1. Get the repository

Clone or copy the full `OraeAevara` repository folder to your machine.

### 2. Install Python dependencies

From the repository root:

```bash
poetry install --with api
```

### 3. Verify certified artifact (should already be present)

The release includes a pre-built calendar artifact at:

```
CALENDAR/models/artifacts/calendar_v1-1-1/
```

Registry pointer:

```
CALENDAR/models/artifacts/registry.json  →  "current": "calendar_v1-1-1"
```

You do **not** need to rebuild artifacts or run certification tests to use the app.

### 4. Optional — validate before launch

```bash
poetry run python scripts/orae_aevara_launcher.py validate
```

---

## First launch

### Windows

Double-click:

```
start_orae_aevara.bat
```

Or from Command Prompt / PowerShell in the repo root:

```bat
start_orae_aevara.bat
```

### macOS / Linux

```bash
chmod +x start_orae_aevara.sh stop_orae_aevara.sh
./start_orae_aevara.sh
```

### What happens

1. Validates Poetry, static frontend export, artifact bundle, and reference data
2. Sets calendar mode to **artifact**
3. Starts the Python API on `http://127.0.0.1:8000` with the static UI mounted
4. Waits until `GET /health` succeeds
5. Verifies `GET /observatory` and opens your system browser

You should see a startup summary similar to:

```
Orae Aevara v1.0.1

Calendar Artifact:
  calendar_v1-1-1 ✓

Calendar Mode:
  artifact ✓

Python API:
  running ✓

Observatory:
  ready ✓

Frontend:
  static UI ready ✓
```

### Using the app

| URL | Purpose |
|-----|---------|
| http://127.0.0.1:8000/observatory | Aevaran Observatory (default) |
| http://127.0.0.1:8000/calendar | Aevaran Calendar |
| http://127.0.0.1:8000/health | API health check |

---

## Stopping the application

### Windows

Double-click `stop_orae_aevara.bat`  
—or— press `Ctrl+C` in the launcher window.

### macOS / Linux

```bash
./stop_orae_aevara.sh
```

The stop script terminates only processes started by the Orae Aevara launcher (tracked in `.orae_aevara/runtime.json`).

---

## Rebuilding the frontend (developers only)

If you change UI code under `AstroApp/`, rebuild the static export before launching:

```bash
cd AstroApp && npm install && cd ..
poetry run python scripts/build_static_frontend.py
```

Or use `packaging/build/build_static_frontend.bat` / `packaging/build/build_static_frontend.sh`.

The build bakes `EXPO_PUBLIC_COSMIC_API_URL` into the bundle (default `http://127.0.0.1:8000`). Override at build time:

```bash
EXPO_PUBLIC_COSMIC_API_URL=http://127.0.0.1:8000 poetry run python scripts/build_static_frontend.py
```

---

## Troubleshooting

### “Poetry is not installed or not on PATH”

Install Poetry and restart your terminal. Verify:

```bash
poetry --version
```

### “Python API dependencies missing”

```bash
poetry install --with api
```

### “Static frontend export missing”

Run the developer build (requires Node.js 18+):

```bash
cd AstroApp && npm install && cd ..
poetry run python scripts/build_static_frontend.py
```

### “Certified artifact folder missing”

The `calendar_v1-1-1` bundle must be present under `CALENDAR/models/artifacts/`.  
Contact your distributor or rebuild using ops scripts (not required for normal users).

### “Artifact registry current is … expected calendar_v1-1-1”

```bash
poetry run python scripts/promote_calendar_artifact.py calendar_v1-1-1
```

### “API did not become healthy in time”

- Port **8000** may be in use by another application.
- Stop other servers or run `stop_orae_aevara.bat` / `.sh` first.
- Check firewall settings for local connections.

### Calendar or Observatory shows “Cannot reach Cosmic API”

The static UI is built with `EXPO_PUBLIC_COSMIC_API_URL=http://127.0.0.1:8000`.  
If you serve the API on a different host or port, rebuild the frontend with the matching URL.

### “Orae Aevara appears to be already running”

```bash
poetry run python scripts/orae_aevara_launcher.py stop
```

Then start again.

---

## Manual startup (advanced)

**Single process — API + static UI**

```bash
export ORACLE_CALENDAR_MODE=artifact
export ORAE_STATIC_FRONTEND_DIR="$(pwd)/frontend/dist"
poetry run uvicorn api.server:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000/observatory in your browser.

---

## More documentation

- [Phase 20.5 static frontend packaging](docs/ORAE_AEVARA_PHASE20_5_STATIC_FRONTEND.md)
- [Runtime dependencies](docs/ORAE_AEVARA_RUNTIME_DEPENDENCIES.md)
- [Packaging inventory](docs/ORAE_AEVARA_PACKAGING_INVENTORY.md)
- [Build pipeline](docs/ORAE_AEVARA_BUILD_PIPELINE.md)
- [AstroApp README](AstroApp/README.md)
