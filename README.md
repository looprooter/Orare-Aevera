# Aevara — Cosmology_v1

**Aevara** is a deterministic **astronomy, astrology, and calendar platform**. The repository folder on disk is `Oracle_LLM/` (product root).

## Subsystems

```
Oracle_LLM/                    ← repository folder on disk (Aevara product root)
├── COSMOLOGY/                 The Aevaran Engine — physical state (Cosmology_v1)
├── CALENDAR/                  The Aevaran Calendar — CosmicState → calendar
├── DIVINATION/                Meaning / symbolic layers (skeleton)
├── DATA/                      Frozen references, Horizons (active datasets)
├── legacy/                    Archived phase docs, audits, removed UI (Phase 18B)
├── AstroApp/                  UI — Observatory + Calendar (presentation only)
├── api/                       HTTP API over CosmicEngine
├── scripts/                   Fetch references, regenerate audits
├── tests/                     regression + certification tests
└── docs/                      Active architecture & handoff (phase reports → legacy/)
```

## Data flow

```
atomic time t (Mayan Epoch)
    → COSMOLOGY.compute_state(t) → CosmicState
    → CALENDAR.compute(state)    → CalendarState
    → DIVINATION.interpret()     → DivinationState (future)
    → AstroApp                   → display only
```

**Observatory** code lives inside `COSMOLOGY/observatory/` but only **measures** against files in `DATA/` — it never changes ephemeris math.

## Quick start

```bash
python -m pytest tests -q
python scripts/generate_cosmology_closure_audit.py
```

```python
from COSMOLOGY import CosmicEngine, compute_state
```

See subsystem READMEs: [`COSMOLOGY/README.md`](COSMOLOGY/README.md), [`CALENDAR/README.md`](CALENDAR/README.md), [`AstroApp/README.md`](AstroApp/README.md), [`legacy/README.md`](legacy/README.md).
