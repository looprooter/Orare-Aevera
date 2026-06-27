# Cosmology_v1 — Scientific Validity Statement (Phase 11)

Measured validation results against frozen Horizons DE441 exports. No calibration was applied.

## Tested span

- Drift validation epochs: 1600–3000
- Barycentric stability years: [1000, 1500, 1600, 1700, 1800, 1900, 2000, 2500, 5000, 10000]

## Planetary accuracy (heliocentric position, km)

- Max position error range: 190.9 – 7044874.6 km

## Lunar accuracy (Δλ, degrees)

- RMS: 0.005473°
- Max: 0.014057°

## Barycentric (Sun @ SSB, km)

- Range: 116.3 – 131.8 km

## Known limitations

- VSOP87B truncated to published IMCCE series — drift grows at extreme epochs
- Lunar model: Meeus Ch.47 (not full ELP2000)
- Earth heliocentric used as EMB proxy in SSB and Sun geometry
- No DE441/SPICE dynamical backend
- Horizons validation only — never used to modify coefficients
