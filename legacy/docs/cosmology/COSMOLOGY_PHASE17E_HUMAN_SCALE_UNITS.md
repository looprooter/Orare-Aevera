# COSMOLOGY Phase 17E — Human-Scale Unit Derivations

**Status:** Implemented  
**Scope:** Derived Metrics + View Model propagation only

---

## Principle

Canonical engine units remain primary. Human-scale fields are **additive** representations in Derived Metrics only.

```
CosmicEngine → Direct Metrics (unchanged) → Derived Metrics (+ human fields) → View Model → UI
```

---

## Conversions (`COSMOLOGY/output/derived/human_units.py`)

| Canonical | Derived |
|-----------|---------|
| `distance_au` | `distance_km`, `distance_million_km` |
| `position_au` x/y/z | `x_km`, `y_km`, `z_km` |
| `speed_au_per_day` | `velocity_km_per_day`, `velocity_km_per_s` |
| `velocity_au_per_day` components | `vx_km_per_s`, `vy_km_per_s`, `vz_km_per_s`, `vx_km_per_day`, … |
| `distance_rate_au_per_day` | `distance_rate_km_per_day`, `distance_rate_km_per_s` |
| `longitude_rate_deg_per_day` | `longitude_rate_arcsec_per_hour` |
| `illumination_fraction` | `illumination_percent` (if not already present) |

**Constants:** `KM_PER_AU = 149597870.7` (IAU 2012), local to derived layer.

**Metadata** (when conversions applied):

```json
{
  "unit_family": "distance",
  "canonical_unit": "AU",
  "derived_units": ["km", "million_km"]
}
```

---

## Application points

| Derived block | Enrichment |
|---------------|------------|
| `heliocentric_human` | Full body snapshots from direct |
| `geocentric_bodies` | In-place enrichment |
| `motion` | Rates + arcsec/hour |
| `lunar` | Distance, rates, illumination |
| `orbital` | Earth, Moon, planets |

**Barycentric:** `distance_from_ssb_km` propagated from direct additive APIs — not recomputed.

---

## Developer Observatory

`heliocentric_states` now uses `derived.heliocentric_human` (canonical + human fields side by side).

---

## Not converted

- Ecliptic longitudes (degrees only)
- Obliquity / nutation (degrees; arcsec where already present)
- Lunar phase angle (degrees)
- Time scales (UTC, TAI, TT, TDB, JD)

---

## Tests

`tests/test_cosmology_phase17e_human_scale_units.py`
