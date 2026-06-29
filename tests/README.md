# Test taxonomy

Pytest discovers all subdirectories under `tests/`.

| Directory | Purpose |
| --- | --- |
| `contract/` | Engine Contract v1 and WASM contract vectors |
| `runtime/` | Production runtime routing — **`offline_core.py`** is the canonical offline invariant suite |
| `runtime/offline_core.py` | Unified pytest offline invariants (CI RUNTIME stage) |
| `runtime/offline_helpers.py` | Test-only surface builders (`runtime_surface()`, `runtime_mode()`, etc.) |
| `release/` | Installer seal, offline seal, manifest integrity, certification |
| `packaging/` | Reserved for packaging-only tests (installer metadata) |
| `calendar/` | Reserved — calendar tests currently at `tests/test_calendar_*` |
| `cosmology/` | Reserved — cosmology tests currently at `tests/test_cosmology_*` |
| `historical/` | Superseded layout/smoke tests (embedded Python, portable ZIP era) |

CI release gate runs: `tests/release/`, `tests/runtime/`, and selected integrity tests.
