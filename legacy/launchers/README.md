# Legacy launcher archive

Pre–Phase 26D bootstrap entrypoints (embedded Python spawners, FastAPI-first wrappers, old web UI launchers) live under `legacy/tools/` and historical docs under `docs/archive/`.

Active governed locations (see `docs/REPOSITORY_CONSTITUTION.md` §10):

| Category | Location |
| --- | --- |
| End-user / sealed installer launchers | `packaging/launchers/` |
| Developer convenience scripts | `scripts/launchers/` |
| Obsolete launcher sources | `legacy/launchers/` (this tree) |

Nothing in this directory is on the production or CI path unless explicitly restored by a phase doc.
