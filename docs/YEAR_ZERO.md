# Year Zero — Epoch Segment Semantics

**Status:** Implemented (Phase 5).

## Anchors

| Instant | Role |
|---------|------|
| **Mayan Epoch** (`t = 0`) | 2012-12-21 11:11:37 UTC — calendrical atomic origin |
| **First vernal equinox after epoch** | End of Epoch Segment; start of Solar Year 1 interval |

The Mayan Epoch is aligned with the **2012 winter solstice** origin and is **independent** from Solar Year 1 numbering.

## Segmentation

```
Epoch Segment (Calendar Year 0):
    Mayan Epoch (t=0) → First Vernal Equinox

Solar Year 1:
    First VE → Second VE

Solar Year 2:
    Second VE → Third VE
    ...
```

## Implementation

`DYNAMIC_CYCLE_INDEXER.build_epoch_segment` produces an `EpochSegmentInstance` spanning `[0, first_vernal_equinox)`.

`DynamicCycleRegistry.epoch_segment` stores this interval alongside `SolarYearInstance`, `LunarCycleInstance`, and `ZodiacWindowInstance` records.

`build_solar_years` continues to produce `SolarYearInstance` records for consecutive vernal-equinox pairs. The first instance (`cycle_index=0`) spans the first complete VE→VE interval — **after** the epoch segment.

## Query behavior

| Helper | Behavior |
|--------|----------|
| `epoch_segment_at(t)` | Returns `EpochSegmentInstance` when `t ∈ [0, first_ve)` |
| `solar_year_at(years, t)` | Returns `SolarYearInstance` when `t` falls in a VE→VE year |
| `solar_year_or_epoch_at(registry, t)` | Returns epoch segment **or** solar year — never neither within indexed span |
| `calendar_solar_year_index_at(registry, t)` | `0` = epoch segment; `1+` = `SolarYearInstance.cycle_index + 1` |

Every timestamp in the graph horizon belongs to **Epoch Segment** or **Solar Year** within indexed coverage. There is no implicit `None` for Year 0.

## Calendar state

`CalendarV1Builder.temporal_state_at()` derives all calendar labels from `EVENT_GRAPHS` + `DYNAMIC_CYCLE_INDEXER` only. `active_solar_sign` comes from `ZodiacWindowInstance.sign` — no COSMOLOGY longitude evaluation.
