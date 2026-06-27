# DIVINATION — What the sky means

## Purpose

Explain **`CosmicState`** (and optionally **`CalendarState`**) in cultural, symbolic, or narrative terms.

DIVINATION does **not**:

- compute ephemerides
- define calendar rules
- render UI

## Interface

```python
class DivinationEngine(ABC):
    def interpret(cosmic, calendar=None) -> DivinationState: ...
```

## Multi-system design

Several engines can run on identical physics:

| System | Example output |
|--------|----------------|
| Western | Sun in Gemini |
| Vedic | Sidereal placements |
| Native symbolic | Seasonal themes, archetypes |
| Scientific | “Moon at full phase”, “Mars near perihelion” |

## Status

Phase 8: `DivinationState` + `DivinationEngine` only; no divination logic implemented yet.
