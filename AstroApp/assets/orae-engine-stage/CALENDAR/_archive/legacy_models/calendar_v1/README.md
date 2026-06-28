# calendar_v1.0

First calendar model on **cosmology_v1** (iteration `.0`).

## Pipeline

```
CosmicState(t)  [cosmology_v1 only via EVENT_RESOLVER]
    → EVENT_GRAPHS/cosmology_v1/*.json
    → CALENDAR_SYNTHESIZER
    → TemporalState
```

## Rules

- All boundary timestamps from **EVENT_RESOLVER** root solving only
- **EVENT_GRAPHS** is storage — never recomputes geometry
- **CALENDAR_SYNTHESIZER** segments between known events only
- Model id string: `calendar_v1.0` (folder: `calendar_v1/`)
