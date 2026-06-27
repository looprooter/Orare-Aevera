# AstroApp

Expo (Expo Go) UI for **Aevara**. Primary surfaces: **Observatory** (live cosmology platforms) and **Calendar**.

## Run

**Terminal 1 — Cosmic API** (from the Aevara repository root — `Oracle_LLM/` on disk):

```bash
poetry install --with api
poetry run python -m api.server
```

**Terminal 2 — Expo** (from `AstroApp`):

```bash
npm start
```

- **Web**: open the web target; API defaults to `http://localhost:8000`
- **Expo Go on a phone**: `AstroApp/.env` sets `EXPO_PUBLIC_COSMIC_API_URL` to your PC’s Wi‑Fi IP. After changing it, restart Expo (`r` in the terminal) and reload the app on your phone.

## Tabs

| Tab | Behavior |
|-----|----------|
| **Observatory** | Default route. Polls `/cosmology/live` every 5s; Developer / Astronomy / Astrology platforms |
| **Calendar** | Loads on mount and navigation (no background poll) |

The legacy Cosmology validation tab was archived in Phase 18B — see [`legacy/ui/cosmology_tab/`](../legacy/ui/cosmology_tab/).
