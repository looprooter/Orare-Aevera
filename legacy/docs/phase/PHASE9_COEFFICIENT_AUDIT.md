# Phase 9 — VSOP87B Coefficient Audit

Source: IMCCE VSOP87B (`ftp.imcce.fr/pub/ephem/planets/vsop87`).

## Pre-Phase 9 production (truncation)

| Body | L | B | R |
|------|---|---|---|
| Earth | L0-L2 | B0 only | R0-R1 |
| Planets | **L0 only** | B0-B1 | R0-R1 |

## Phase 9 target

Minimum: **L0-L3**, **B0-B2**, **R0-R2** per body.
Implemented: **L0-L4**, **B0-B3**, **R0-R3** (all IMCCE terms up to per-level caps).

## Term counts after Phase 9 fetch

| Body | L0 | L1 | L2 | L3 | L4 | B0 | B1 | B2 | B3 | R0 | R1 | R2 | R3 |
|------|---|---|---|---|---|---|---|---|---|---|---|---|---|
| earth | 477/477 | 250/270 | 109/109 | 13/13 | 8/8 | 120/166 | 60/125 | 30/56 | 10/10 | 250/407 | 120/218 | 60/98 | 12/12 |
| mercury | 500/1368 | 250/791 | 120/371 | 60/139 | 23/23 | 120/718 | 60/428 | 30/198 | 15/39 | 250/1040 | 120/604 | 60/267 | 30/94 |
| venus | 331/331 | 196/196 | 64/64 | 5/5 | 4/4 | 120/180 | 60/111 | 30/48 | 10/10 | 250/265 | 120/153 | 56/56 | 6/6 |
| mars | 500/1064 | 250/628 | 120/285 | 60/138 | 30/44 | 120/362 | 60/224 | 30/115 | 15/43 | 250/870 | 120/485 | 60/244 | 30/110 |
| jupiter | 500/661 | 250/298 | 120/137 | 60/70 | 30/34 | 120/198 | 60/90 | 30/62 | 15/27 | 250/551 | 120/254 | 60/112 | 30/59 |
| saturn | 500/1107 | 250/614 | 120/304 | 60/111 | 30/48 | 120/409 | 60/195 | 30/83 | 15/37 | 250/943 | 120/467 | 60/242 | 30/88 |
| uranus | 500/1174 | 250/583 | 120/225 | 60/63 | 8/8 | 120/290 | 60/123 | 30/36 | 13/13 | 250/1146 | 120/547 | 60/213 | 30/64 |
| neptune | 462/462 | 209/209 | 57/57 | 18/18 | — | 120/161 | 49/49 | 13/13 | 2/2 | 250/514 | 120/229 | 60/65 | 21/21 |

## Expected impact

- **Longitude (L1-L4)**: largest gain for outer planets; fixes multi-degree heliocentric errors.
- **Latitude (B2-B3)**: refines ecliptic z for vector comparisons.
- **Radius (R2-R3)**: reduces position_error_km for Mars–Neptune.

No Horizons fitting — coefficients are published VSOP87B only.

## Production wiring (Phase 9)

| Body | Module | Evaluation |
|------|--------|------------|
| Earth | `vsop87_data.py` (legacy) | mean L + L0–L2 × 1e-8 rad; B0; R0–R1 |
| Planets | `vsop87_planet_l_data.py` + `vsop87_planet_rb_data.py` | `_eval_series_physical` (radians / AU) |

Expanded Earth coefficients live in `vsop87_earth_expanded.py` for audit reference; the Sun path keeps the proven legacy subset until a barycentric review (Phase 10+).

Planet longitude must **not** use the legacy `1e-8` scale or mean-longitude offset — IMCCE VSOP87B L series are already in radians.
