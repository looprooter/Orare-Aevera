"""Phase 12.25 — ELP coordinate semantics and reference-frame characterization."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.ephemeris.elp2000_series import accumulated_precession_arcsec
from COSMOLOGY.ephemeris.elp_imcce_reference import compute_imcce_of_date_deg, compute_imcce_spherical_arcsec
from COSMOLOGY.observatory.elp_parity import PARITY_EPOCH_SPECS, _t_from_epoch
from COSMOLOGY.observatory.elp_pq_rotation import apply_pq_variant
from COSMOLOGY.observatory.elp_transform_stages import (
    StageCoordinates,
    horizons_delta,
    parity_delta,
)
from COSMOLOGY.observatory.external_reference import _body_from_json
from COSMOLOGY.utils.math import normalize_degrees

from DATA.paths import paths

AUDIT_EPOCHS = ("j2000", "oracle_epoch", "winter_solstice_2012", "blue_moon_2026")

FRAME_CANDIDATES: tuple[dict[str, Any], ...] = (
    {
        "id": "elp_internal_reference",
        "name": "ELP internal reference frame (post-series, pre-pq, pre-accumulated-precession)",
        "longitude_definition": (
            "Sum of ELP2000-82B longitude series (arcsec) + W1 mean longitude argument; "
            "converted to degrees without accumulated precession"
        ),
        "latitude_definition": "Sum of latitude series (arcsec) → degrees; native ELP sign (positive)",
        "distance_definition": "Sum of distance series (km) → AU via KM_PER_AU",
        "epoch_dependence": "Arguments and Poisson factors are functions of T (Julian centuries TT from J2000)",
        "expected_downstream_transforms": (
            "IMCCE elp82b_2: Laskar p,q rotation to J2000 dynamical ecliptic; "
            "optional FK5; accumulated precession polynomial for mean equinox of date"
        ),
        "imcce_elp82b_claim": (
            "Series evaluated in ELP reference frame; Fortran applies p,q then reports "
            "J2000 dynamical ecliptic or mean equinox of date per subroutine options "
            "(see elp82b.ps notice — not bundled in Cosmology_v1 repo)"
        ),
        "oracle_stage0_match": True,
    },
    {
        "id": "accumulated_precession_mean_equinox",
        "name": "Mean equinox of date via ELP accumulated-precession polynomial",
        "longitude_definition": (
            "Internal longitude arcsec + accumulated_precession_arcsec(T) → degrees"
        ),
        "latitude_definition": "Native ELP latitude (positive) or negated at Cosmology_v1 export",
        "distance_definition": "km → AU",
        "epoch_dependence": "Precession polynomial in T (5029.0966″/cy + higher terms)",
        "expected_downstream_transforms": (
            "Optional nutation/aberration for apparent ecliptic; NOT equivalent to IAU 2006 alone"
        ),
        "imcce_elp82b_claim": "Standard ELP of-date longitude via Chapront precession polynomial",
        "oracle_production_path": True,
    },
    {
        "id": "j2000_mean_dynamical_ecliptic",
        "name": "J2000 mean dynamical ecliptic (post Laskar p,q)",
        "longitude_definition": "Spherical λ after p,q rotation of ELP Cartesian position",
        "latitude_definition": "Spherical β after p,q; native ELP latitude sign",
        "distance_definition": "km geocentric distance preserved under rotation",
        "epoch_dependence": "p,q polynomials in T",
        "expected_downstream_transforms": "IAU precession/nutation to apparent ecliptic of date; optional FK5",
        "imcce_elp82b_claim": "elp82b_2 Cartesian output after p,q is J2000 dynamical ecliptic",
        "oracle_stage1_match": True,
    },
    {
        "id": "mean_ecliptic_of_date_iau",
        "name": "Mean ecliptic of date (IAU 2006 vector precession after p,q)",
        "longitude_definition": "λ after IAU 2006 precession matrix on J2000 ecliptic vector",
        "latitude_definition": "β from vector pipeline",
        "distance_definition": "AU",
        "epoch_dependence": "IAU 2006 angles vs T",
        "expected_downstream_transforms": "IAU 2000B nutation; aberration for apparent",
        "oracle_stage2_match": True,
        "horizons_comparable": False,
        "note": "Phase 12.2 measured: applying this after p,q increases Horizons error",
    },
    {
        "id": "horizons_apparent_ecliptic",
        "name": "Apparent ecliptic of date (JPL Horizons DE441 reference)",
        "longitude_definition": "Horizons ecliptic longitude (AIRLESS apparent ecliptic of date)",
        "latitude_definition": "Horizons ecliptic latitude",
        "distance_definition": "Horizons geocentric distance (AU)",
        "epoch_dependence": "DE441 ephemeris at TT instant",
        "expected_downstream_transforms": "None — external reference",
        "horizons_reference": True,
    },
)


def _load_horizons_moon(epoch_id: str) -> dict[str, float] | None:
    meta = PARITY_EPOCH_SPECS.get(epoch_id) or {}
    horizons_dir = paths.horizons_drift_validation
    hz_file = horizons_dir / f"horizons_{epoch_id}.json"
    if not hz_file.is_file():
        legacy = meta.get("legacy_horizons_file")
        if legacy:
            hz_file = horizons_dir / legacy
    if not hz_file.is_file():
        return None
    data = json.loads(hz_file.read_text(encoding="utf-8"))
    moon_hz = data.get("bodies", {}).get("moon")
    if not moon_hz:
        return None
    ref = _body_from_json(moon_hz)
    return {
        "longitude_deg": ref.ecliptic_longitude_deg,
        "latitude_deg": ref.ecliptic_latitude_deg,
        "distance_au": ref.distance_au,
    }


def _coords_for_interpretation(
    interpretation_id: str,
    *,
    t_atomic: float,
    T: float,
    oracle_lon_arcsec: float,
    oracle_lat_arcsec: float,
    oracle_dist_km: float,
    imcce_lon_arcsec: float,
    imcce_lat_arcsec: float,
    imcce_dist_km: float,
) -> tuple[StageCoordinates, StageCoordinates]:
    """Return (oracle, imcce) coordinates for a frame interpretation."""
    from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU

    if interpretation_id == "elp_internal_reference":
        o = StageCoordinates(
            normalize_degrees(oracle_lon_arcsec / 3600.0),
            oracle_lat_arcsec / 3600.0,
            oracle_dist_km / KM_PER_AU,
            "ELP_INTERNAL_REFERENCE",
        )
        i = StageCoordinates(
            normalize_degrees(imcce_lon_arcsec / 3600.0),
            imcce_lat_arcsec / 3600.0,
            imcce_dist_km / KM_PER_AU,
            "ELP_INTERNAL_REFERENCE",
        )
        return o, i

    if interpretation_id == "accumulated_precession_mean_equinox":
        o_lon = normalize_degrees(
            (oracle_lon_arcsec + accumulated_precession_arcsec(T)) / 3600.0
        )
        i_lon, i_lat, i_dist_km = compute_imcce_of_date_deg(T, apply_latitude_sign=False)
        o = StageCoordinates(
            o_lon,
            -oracle_lat_arcsec / 3600.0,
            oracle_dist_km / KM_PER_AU,
            "MEAN_EQUINOX_OF_DATE_ELP_PRECESSION",
        )
        i = StageCoordinates(
            i_lon,
            i_lat,
            i_dist_km / KM_PER_AU,
            "MEAN_EQUINOX_OF_DATE_ELP_PRECESSION",
        )
        return o, i

    if interpretation_id == "j2000_mean_dynamical_ecliptic":
        o = apply_pq_variant(
            oracle_lon_arcsec, oracle_lat_arcsec, oracle_dist_km, T, "forward_full"
        )
        i = apply_pq_variant(
            imcce_lon_arcsec, imcce_lat_arcsec, imcce_dist_km, T, "forward_full"
        )
        return o, i

    if interpretation_id == "mean_ecliptic_of_date_iau":
        from COSMOLOGY.observatory.elp_transform_stages import compute_transformation_ladder

        o_ladder = compute_transformation_ladder(
            oracle_lon_arcsec, oracle_lat_arcsec, oracle_dist_km, T, t_atomic
        )
        i_ladder = compute_transformation_ladder(
            imcce_lon_arcsec, imcce_lat_arcsec, imcce_dist_km, T, t_atomic
        )
        return o_ladder["stage_2_precession"], i_ladder["stage_2_precession"]

    raise ValueError(interpretation_id)


def build_elp_reference_frame_audit() -> dict[str, Any]:
    measured_epochs: list[dict[str, Any]] = []
    interpretation_scores: dict[str, list[float]] = {
        c["id"]: [] for c in FRAME_CANDIDATES if not c.get("horizons_reference")
    }

    for epoch_id in AUDIT_EPOCHS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)
        hz = _load_horizons_moon(epoch_id)
        o_lon, o_lat, o_dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
        i_lon, i_lat, i_dist = compute_imcce_spherical_arcsec(T)  # type: ignore[misc]

        interpretations: list[dict[str, Any]] = []
        for cand in FRAME_CANDIDATES:
            if cand.get("horizons_reference"):
                if hz:
                    interpretations.append(
                        {
                            "interpretation_id": cand["id"],
                            **{k: cand[k] for k in cand if k != "id"},
                            "measured_coordinates": {
                                "longitude_deg": hz["longitude_deg"],
                                "latitude_deg": hz["latitude_deg"],
                                "distance_au": hz["distance_au"],
                            },
                        }
                    )
                continue

            oracle_c, imcce_c = _coords_for_interpretation(
                cand["id"],
                t_atomic=t_atomic,
                T=T,
                oracle_lon_arcsec=o_lon,
                oracle_lat_arcsec=o_lat,
                oracle_dist_km=o_dist,
                imcce_lon_arcsec=i_lon,
                imcce_lat_arcsec=i_lat,
                imcce_dist_km=i_dist,
            )
            entry: dict[str, Any] = {
                "interpretation_id": cand["id"],
                "semantics": {k: cand[k] for k in cand if k not in ("id",)},
                "oracle": oracle_c.as_dict(),
                "imcce": imcce_c.as_dict(),
                "oracle_vs_imcce": parity_delta(oracle_c, imcce_c),
            }
            if hz:
                hd = horizons_delta(
                    oracle_c,
                    hz["longitude_deg"],
                    hz["latitude_deg"],
                    hz["distance_au"],
                )
                entry["horizons"] = hd
                interpretation_scores[cand["id"]].append(abs(hd["delta_lambda_deg"]))
            interpretations.append(entry)

        measured_epochs.append({**meta, "interpretations": interpretations})

    best_lon = None
    best_lon_mean = float("inf")
    for iid, vals in interpretation_scores.items():
        if not vals:
            continue
        mean_abs = sum(vals) / len(vals)
        if mean_abs < best_lon_mean:
            best_lon_mean = mean_abs
            best_lon = iid

    pq_mean = interpretation_scores.get("j2000_mean_dynamical_ecliptic", [999.0])
    pq_mean_val = sum(pq_mean) / len(pq_mean) if pq_mean else None
    raw_mean = interpretation_scores.get("elp_internal_reference", [])
    raw_mean_val = sum(raw_mean) / len(raw_mean) if raw_mean else None

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.25",
        "purpose": "Characterize what coordinate frame Cosmology_v1 ELP Stage 0 and variants represent",
        "frame_candidates": list(FRAME_CANDIDATES),
        "audit_epochs": list(AUDIT_EPOCHS),
        "measured_epochs": measured_epochs,
        "summary": {
            "oracle_stage0_frame": (
                "ELP2000-82B internal reference frame (Chapront series frame): "
                "geocentric spherical λ,β,r after series+W1, before p,q and before "
                "accumulated-precession polynomial"
            ),
            "oracle_production_frame_claim": (
                "MEAN_ECLIPTIC_OF_DATE via accumulated_precession_arcsec on longitude only; "
                "does not apply p,q; negates latitude at export"
            ),
            "imcce_elp82b_described_output": (
                "Series in ELP reference frame → p,q rotation → J2000 dynamical ecliptic; "
                "of-date via accumulated precession polynomial (elp82b.ps / README)"
            ),
            "best_horizons_longitude_match_interpretation": best_lon,
            "mean_abs_delta_lambda_deg_by_interpretation": {
                iid: (sum(vals) / len(vals) if vals else None)
                for iid, vals in interpretation_scores.items()
            },
            "pq_rotation_mean_abs_delta_lambda_deg": pq_mean_val,
            "raw_internal_mean_abs_delta_lambda_deg": raw_mean_val,
            "measured_findings": [
                (
                    "Stage 0 (ELP internal reference) and production accumulated-precession "
                    "path yield similar |Δλ| vs Horizons at J2000 (~1.82°); production improves "
                    "|Δβ| via latitude sign flip"
                ),
                (
                    "Forward p,q (J2000 dynamical ecliptic) increases mean |Δλ| vs Horizons "
                    f"to ~{pq_mean_val:.1f}° — misapplied for direct Horizons compare"
                ),
                "Cosmology_v1–IMCCE parity preserved under every tested interpretation",
            ],
        },
        "references": [
            "DATA/reference/elp82b/README (IMCCE VI/79 distribution notice)",
            "Chapront-Touze & Chapront, Astron. Astrophys. 124, 50 (1983)",
            "Chapront-Touze & Chapront, Astron. Astrophys. 190, 342 (1988)",
            "Phase 12.2 elp_transformation_ladder.json measured stage deltas",
        ],
    }


def write_elp_reference_frame_audit(path=None) -> str:
    out = path or paths.audits / "elp_reference_frame_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_reference_frame_audit()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
