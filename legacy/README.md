# Legacy archive (Phase 18B)

This directory holds **frozen historical artifacts** moved out of the active workspace during Phase 18B hygiene cleanup. Nothing here is required for production runtime of the Aevaran Engine, Calendar, or AstroApp Observatory.

## Contents

| Path | Description |
|------|-------------|
| `docs/phase/` | Phase reports (`PHASE*.md`, audit JSON companions) |
| `docs/cosmology/` | Cosmology phase audits (`COSMOLOGY_PHASE*.md`, including 18A.1/18A.2) |
| `docs/calendar/` | Calendar phase audits (`CALENDAR_PHASE*.md`) |
| `data/audits/` | Generated accuracy, drift, and certification JSON (resolved via `DATA/paths.py`) |
| `data/horizons/` | Archived oracle-epoch Horizons reference snapshots |
| `scratch/` | Stray root-level debug/test output (`.txt`, `.log`) — Phase 21.2 relocations |
| `examples/` | Archived demo scripts (`main.py`) |
| `artifacts/` | Archived calendar bundles (`calendar_v1-1-12`, refresh workspace) |
| `astroapp/` | Archived AstroApp experiments (`calendar_ui_v1/`, `calendar_ui_v1_diagnostics/`) |
| `tools/` | Obsolete embedded-Python builders and FastAPI-era verifiers (Phase 26E.4) |
| `launchers/` | Historical bootstrap entrypoints (Phase 26E.5 governance) |
| `packaging/` | Historical `runtime_manifest.json` (Phase 20–21) |
| `archive/packaging/` | Superseded packaging sources (`orae_aevara.c`) |
| `ui/cosmology_tab/` | Removed Cosmology tab UI (superseded by Observatory) |

## Active documentation

Live architecture and handoff docs remain in [`docs/`](../docs/):

- `FRAME_SYSTEMS.md`, `TIME_SYSTEMS.md`, `CALENDAR_HANDOFF_PROMPT.md`
- `COSMOLOGY_VALIDATED_RANGE.md`, `ARCHITECTURE_LOCK.md`, etc.

## Path resolution

Audit and archived Horizons files are still reachable through `DATA/paths.py` (`paths.audits`, `paths.legacy_horizons`, drift-validation helpers). Scripts and tests continue to work without copying data back to `DATA/audits/`.

## Not moved

- **`Oracle_LLM/` disk folder name** — this repository root; renaming the folder is out of scope.
- **Engine, Calendar, Observatory pipeline** — unchanged in 18B.
- **Active `DATA/reference/`, `DATA/horizons/` (non-oracle)** — still under `DATA/`.

Safe to browse for forensic reference. Do not treat as source of truth for current architecture.

Repository governance: [docs/REPOSITORY_CONSTITUTION.md](../docs/REPOSITORY_CONSTITUTION.md).
