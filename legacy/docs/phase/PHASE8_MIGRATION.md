# Phase 8 — Migration Notes

## Repository root

**`Oracle_LLM/` is the Oracle product root.** Do not create a nested `Oracle/` directory.

**`AstroApp/` is the UI layer** (shown as `/UI` in architecture diagrams). No separate `UI/` folder.

## Import paths (unchanged)

```python
from COSMOLOGY import CosmicEngine, compute_state
from COSMOLOGY.ephemeris import VSOP87Backend
from COSMOLOGY.observatory import run_observatory_snapshot
```

New optional imports:

```python
from CALENDAR import CalendarEngine, CalendarState
from DIVINATION import DivinationEngine, DivinationState
from DATA.paths import paths
```

## Artifact path changes

Update any hard-coded paths in external tooling:

| Artifact | New path |
|----------|----------|
| Accuracy report | `DATA/audits/accuracy_report.json` |
| Scorecard | `DATA/audits/scorecard.json` |
| Vector validation report | `DATA/audits/vector_validation_report.json` |
| Planetary audit | `DATA/audits/planetary_audit.json` |
| Stability report | `DATA/stability/stability_report.json` |
| J2000 archive | `DATA/reference/j2000_state_vectors.json` |
| Theory registry | `DATA/reference/theory_registry.json` |
| Horizons geocentric epoch | `DATA/horizons/horizons_{epoch}.json` |
| Horizons heliocentric vectors | `DATA/horizons/vectors/{epoch}.json` |
| Blue Moon snapshot | `DATA/validation/blue_moon_2026.json` |

## Code that stayed in COSMOLOGY

| Module | Role |
|--------|------|
| `COSMOLOGY/accuracy/report.py` | **Generates** audits → writes `DATA/audits/` |
| `COSMOLOGY/observatory/` | Comparison **logic** (reads `DATA/`) |
| `COSMOLOGY/reference/epochs.py` | Epoch registry (code) |
| `COSMOLOGY/reference/validation_manifest.py` | Manifest builder |

## Stub directories

- `COSMOLOGY/observatory/external_data/README.md` — points to `DATA/`
- `COSMOLOGY/reference/README.md` — JSON moved to `DATA/reference/`

## pyproject.toml

Packages now include `COSMOLOGY`, `DATA`, `CALENDAR`, `DIVINATION`. Pytest `pythonpath = ["."]` ensures imports without reinstall during development.

## Validation manifest

Re-run `python scripts/fetch_reference_data.py --validation-manifest` to refresh `DATA/reference/validation_manifest.json` with `DATA/`-relative paths.
