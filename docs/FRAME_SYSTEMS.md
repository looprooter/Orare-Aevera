# Aevara Coordinate Frame Systems

Every computed position carries explicit frame metadata. There are no hidden assumptions.

Audit module: `COSMOLOGY/astronomy/frame_transform.py`  
Static map: `frame_audit_report()` in that module.

## Frames used by the Core Engine

| Frame | Bodies | Notes |
|-------|--------|-------|
| `ECLIPTIC_J2000` | Sun, planets (VSOP87) | Geocentric Sun = −heliocentric Earth; aberration in J2000 |
| `MEAN_ECLIPTIC_OF_DATE` | Moon (Meeus Ch. 47) | Geocentric lunar theory of date |

## Frames used by Observatory (JPL Horizons)

| Frame | Source |
|-------|--------|
| `ECLIPTIC_OF_DATE` | Horizons OBSERVER, apparent, AIRLESS |
| `J2000` | Horizons VECTORS (`REF_SYSTEM=J2000`) |

## Frame relationships

```mermaid
flowchart TB
  ICRF["ICRF ≈ J2000 (engine)"]
  J2000E["Ecliptic J2000"]
  MeanEOD["Mean ecliptic of date"]
  TrueEOD["True ecliptic of date"]
  ICRF --> J2000E
  J2000E -->|"IAU 2006 precession"| MeanEOD
  MeanEOD -->|"IAU 2000B nutation"| TrueEOD
```

## Equatorial systems

RA/Dec are derived from ecliptic Cartesian vectors via mean obliquity at epoch:

- Rotation: ecliptic → equatorial (`COSMOLOGY.utils.vectors.ecliptic_to_equatorial`)
- Obliquity: IAU 2006 mean (`COSMOLOGY.orientation.obliquity`)
- Nutation: applied in frame-transform pipeline for Observatory harmonization

## Observatory harmonization

When engine and external frames differ, the Observatory applies **explicit** conversion before error metrics:

- VSOP87 `ECLIPTIC_J2000` → precession + nutation → compare to JPL apparent ecliptic-of-date
- Reported fields: `engine_frame`, `external_frame`, `conversion_applied`

The Core Engine is never modified during validation.

## Supported conversion labels

`ICRF`, `J2000`, `ECLIPTIC_J2000`, `MEAN_ECLIPTIC_OF_DATE`, `TRUE_ECLIPTIC_OF_DATE`, `ECLIPTIC_OF_DATE`, `MEAN_EQUATOR_OF_DATE`, `TRUE_EQUATOR_OF_DATE` (see `COSMOLOGY.utils.frames.CoordinateFrame`).

## Barycentric origins

State-vector archives record origin explicitly:

- `SUN` — heliocentric major planets  
- `SOLAR_SYSTEM_BARYCENTER` — Sun offset from SSB  
- `EARTH` — helper for vector re-origin (diagnostics)

Barycenter mass weighting: `COSMOLOGY.astronomy.barycenter` (diagnostics only).
