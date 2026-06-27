# Cosmology_v1 Time Systems

Canonical explanation of how time is represented inside Cosmology_v1.

Machine-readable audit: `COSMOLOGY/time/time_audit.json`.

## Design principle

Ephemeris mathematics uses **uniform atomic scales** (TAI → TT → TDB). **UTC** exists for human synchronization and leap-second boundaries only. UTC irregularities do not enter VSOP87, lunar, or orientation series.

## Scale hierarchy

```mermaid
flowchart LR
  UTC["UTC (civil)"]
  TAI["TAI (atomic)"]
  TT["TT (ephemeris)"]
  TDB["TDB (barycentric)"]
  UTC -->|"leap second table"| TAI
  TAI -->|"+ 32.184 s constant"| TT
  TT -->|"relativistic approx"| TDB
```

## Mayan Epoch vs J2000

| Anchor | Instant | Role |
|--------|---------|------|
| **Mayan Epoch** | 2012-12-21 11:11:37 UTC | Calendrical `t = 0`; atomic clock origin |
| **J2000.0** | 2000-01-01 12:00:00 TT (JD 2451545.0) | VSOP87 / IAU series origin |

These must never be conflated. Moving Mayan Epoch would break calendar semantics; moving J2000 would break every ephemeris series.

## Conversions (implementation)

- **Atomic time** `t`: seconds since Mayan Epoch (`COSMOLOGY.time.atomic_time`).
- **TT**: `t_tt = t_tai + 32.184` with TAI from leap-second table (`COSMOLOGY.time.scales`).
- **Julian Date**: `COSMOLOGY.time.julian_date.julian_date(t)`.
- **TDB − TT**: `tdb_minus_tt_seconds(jd_tt)` — Morrison & Stephenson style approximation, sub-2 ms class.

## Winter solstice 2012

A separate published instant — `2012-12-21 11:11:37.627 UTC` — marks the JPL winter solstice (Sun apparent λ = 270°). It differs from Mayan Epoch by 627 ms and is used only for Observatory validation.

## References

- IAU 1991 / 2006 time resolutions  
- IERS Bulletin C (leap seconds)  
- VSOP87 time argument τ  
- JPL Horizons documentation (DE441, TDB)
