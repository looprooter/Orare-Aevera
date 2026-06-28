# CALENDAR `_archive/`

Forensic and deprecated artifacts only — **not on the production pipeline**.

| Subfolder | Contents |
|-----------|----------|
| `legacy_models/calendar_v1/` | Phase 12 compatibility shim → `models/calendar_live` |
| `legacy_graphs/cosmology_v1/` | Phase 3 event graph bundle (byte-identical to `event_graph_v1-1`) |
| `phase11_forensics/` | Phase 11.14–11.17 read-only audits |
| `shadow_audits/` | Rule C exhaustion shadow (equivalence reference) |
| `deprecated_reconcilers/` | Superseded `swas_v2_boundary_optimizer` |
| `synthesizer_shims/` | Deprecated `partitioning` re-export |

Legacy import shims (`CALENDAR_INDEXER`, `CALENDAR_SYNTHESIZER`, etc.) were removed post–Phase 12 audit (zero repo references). Regenerate via `scripts/phase12_write_shims.py` if external consumers need them.
