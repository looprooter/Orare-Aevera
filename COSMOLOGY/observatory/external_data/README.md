# Moved (Phase 8)

Horizons and validation JSON files now live under **`DATA/`**:

- `DATA/horizons/` — `horizons_*.json`
- `DATA/horizons/vectors/` — heliocentric vector epochs
- `DATA/validation/` — `blue_moon_2026.json`, `winter_solstice_2012.json`, etc.

Loaders in `COSMOLOGY.observatory.external_reference` resolve via `DATA.paths`.
