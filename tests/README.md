# Test taxonomy

Pytest discovers all subdirectories under `tests/`.

| Directory | Purpose |
| --- | --- |
| `contract/` | Engine Contract v1 and WASM contract vectors |
| `runtime/` | Production runtime routing, offline guarantees, launcher isolation |
| `release/` | Installer seal, offline seal, manifest integrity, certification |
| `packaging/` | Reserved for packaging-only tests (installer metadata) |
| `calendar/` | Reserved — calendar tests currently at `tests/test_calendar_*` |
| `cosmology/` | Reserved — cosmology tests currently at `tests/test_cosmology_*` |
| `historical/` | Superseded layout/smoke tests (embedded Python, portable ZIP era) |

CI release gate runs: `tests/release/`, `tests/runtime/`, and selected integrity tests.
