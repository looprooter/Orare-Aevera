# DATA — Cosmology_v1 datasets and audit artifacts

This layer holds **frozen files** used for validation, provenance, and reporting. It does not compute celestial positions.

| Directory | Contents |
|-----------|----------|
| `reference/` | Registries, coefficient archives, J2000 vectors, manifests |
| `horizons/` | Frozen NASA/JPL Horizons DE441 exports |
| `validation/` | Named event snapshots (Blue Moon, solstices) |
| `audits/` | *(Phase 18B)* moved to `legacy/data/audits/` — resolved via `paths.audits` |
| `stability/` | Long-range structural sanity reports |

Path resolution: `DATA/paths.py` (`REPO_ROOT`, `RepoDataPaths`).

Regenerate audits: `PYTHONPATH=. python scripts/regenerate_all_audits.py`
