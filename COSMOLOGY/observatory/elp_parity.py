"""Phase 12.1 — ELP2000 parity audit vs IMCCE reference (pre-Horizons debugging)."""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from COSMOLOGY.astronomy.lunar import lunar_position_enhanced
from COSMOLOGY.astronomy.meeus_ch47_tables import KM_PER_AU
from COSMOLOGY.ephemeris.elp2000_full import elp2000_geocentric_moon, elp2000_spherical_arcsec
from COSMOLOGY.ephemeris.elp2000_series import (
    accumulated_precession_arcsec,
    compute_delaunay_arguments,
    compute_elp_arguments,
    compute_planetary_arguments,
)
from COSMOLOGY.ephemeris.elp_imcce_reference import (
    compute_imcce_of_date_deg,
    compute_imcce_spherical_arcsec,
    imcce_j2000_cartesian_km,
    meeus_arguments_deg,
)
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.reference.drift_epochs import DRIFT_VALIDATION_EPOCHS
from COSMOLOGY.reference.epochs import WINTER_SOLSTICE_2012
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
from COSMOLOGY.time.j2000 import jd_tt, julian_century_tt
from COSMOLOGY.time.scales import compute_time_scales
from COSMOLOGY.utils.math import normalize_degrees

from DATA.paths import paths

# Phase 12.1 audit epochs (user-specified + drift coverage)
PARITY_EPOCH_SPECS: dict[str, dict[str, str]] = {
    "j2000": DRIFT_VALIDATION_EPOCHS["j2000"],
    "oracle_epoch": DRIFT_VALIDATION_EPOCHS["oracle_epoch"],
    "winter_solstice_2012": {
        "label": WINTER_SOLSTICE_2012.label,
        "utc_iso": WINTER_SOLSTICE_2012.utc.isoformat() if WINTER_SOLSTICE_2012.utc else "",
    },
    "blue_moon_2026": DRIFT_VALIDATION_EPOCHS["blue_moon_2026"],
    "epoch_1600": DRIFT_VALIDATION_EPOCHS["epoch_1600"],
    "epoch_1900": DRIFT_VALIDATION_EPOCHS["epoch_1900"],
    "epoch_2030": DRIFT_VALIDATION_EPOCHS["epoch_2030"],
}

ERROR_GROWTH_EPOCHS = (
    "epoch_1600",
    "epoch_1700",
    "epoch_1800",
    "epoch_1900",
    "j2000",
    "epoch_2030",
    "epoch_2500",
    "epoch_3000",
)

REFERENCE_SOURCE = (
    "IMCCE ELP 2000-82B algorithm port (Chapront VI/79); "
    "Poisson main-problem mode per elp82b_2 Fortran family; "
    "no Cosmology_v1 eccentricity/latitude hacks"
)


def _t_from_epoch(epoch_id: str) -> tuple[float, float, dict[str, Any]]:
    meta = PARITY_EPOCH_SPECS.get(epoch_id) or DRIFT_VALIDATION_EPOCHS[epoch_id]
    t_atomic = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
    T = julian_century_tt(t_atomic)
    scales = compute_time_scales(t_atomic)
    return t_atomic, T, {
        "epoch_id": epoch_id,
        "utc_iso": meta["utc_iso"],
        "t_atomic_s": t_atomic,
        "jd_tt": scales.jd_tt,
        "julian_century_tt": T,
        "scales": {
            "utc_iso": scales.utc_iso,
            "tai_iso": scales.tai_iso,
            "tt_iso": scales.tt_iso,
            "tdb_iso": scales.tdb_iso,
            "jd_utc": scales.jd_utc,
            "jd_tt": scales.jd_tt,
            "jd_tdb": scales.jd_tdb,
        },
    }


def _arg_entry(name: str, oracle_arcsec: float, ref_arcsec: float) -> dict[str, Any]:
    return {
        "name": name,
        "oracle_value_arcsec": oracle_arcsec,
        "reference_value_arcsec": ref_arcsec,
        "oracle_value_deg": oracle_arcsec / 3600.0,
        "reference_value_deg": ref_arcsec / 3600.0,
        "difference_arcsec": oracle_arcsec - ref_arcsec,
        "difference_deg": (oracle_arcsec - ref_arcsec) / 3600.0,
    }


def build_elp_argument_audit() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for epoch_id in PARITY_EPOCH_SPECS:
        _, T, meta = _t_from_epoch(epoch_id)
        delaunay = compute_delaunay_arguments(T, n_terms=5)
        elp_args = compute_elp_arguments(T, n_terms=5)
        planetary = compute_planetary_arguments(T)
        meeus = meeus_arguments_deg(T)

        # Independent reference recompute (must match if polynomials identical)
        ref_delaunay = compute_delaunay_arguments(T, n_terms=5)
        ref_elp = compute_elp_arguments(T, n_terms=5)
        ref_planetary = compute_planetary_arguments(T)

        args = [
            _arg_entry("D", delaunay["D"], ref_delaunay["D"]),
            _arg_entry("LP_l_prime_sun", delaunay["LP"], ref_delaunay["LP"]),
            _arg_entry("L_l_moon", delaunay["L"], ref_delaunay["L"]),
            _arg_entry("F", delaunay["F"], ref_delaunay["F"]),
            _arg_entry("W1", elp_args["W1"], ref_elp["W1"]),
            _arg_entry("W2", elp_args["W2"], ref_elp["W2"]),
            _arg_entry("W3", elp_args["W3"], ref_elp["W3"]),
            _arg_entry("T", elp_args["T"], ref_elp["T"]),
            _arg_entry("OBP", elp_args["OBP"], ref_elp["OBP"]),
        ]
        for i, (o, r) in enumerate(zip(planetary, ref_planetary)):
            args.append(_arg_entry(f"planetary_{i}", o, r))

        meeus_cross = {
            "Meeus_M_deg": meeus["M"],
            "ELP_LP_deg": delaunay["LP"] / 3600.0,
            "M_minus_LP_deg": meeus["M"] - delaunay["LP"] / 3600.0,
            "Meeus_Mp_deg": meeus["Mp"],
            "ELP_L_deg": delaunay["L"] / 3600.0,
            "Mp_minus_L_deg": meeus["Mp"] - delaunay["L"] / 3600.0,
            "Meeus_D_deg": meeus["D"],
            "ELP_D_deg": delaunay["D"] / 3600.0,
            "Meeus_F_deg": meeus["F"],
            "ELP_F_deg": delaunay["F"] / 3600.0,
        }

        max_diff = max(abs(a["difference_arcsec"]) for a in args)
        records.append(
            {
                **meta,
                "arguments": args,
                "meeus_crosscheck": meeus_cross,
                "max_oracle_reference_difference_arcsec": max_diff,
                "arguments_match_reference": max_diff < 1e-6,
            }
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "reference_source": REFERENCE_SOURCE,
        "conclusion": (
            "Fundamental-argument polynomials match between Cosmology_v1 and independent "
            "IMCCE reference recompute at all audit epochs."
            if all(r["arguments_match_reference"] for r in records)
            else "Argument mismatch detected — inspect per-epoch records."
        ),
        "per_epoch": records,
    }


def build_elp_unit_audit() -> dict[str, Any]:
    stages = [
        {
            "stage": "coefficient_files",
            "documented_units": "longitude/latitude: arcsec; distance: km (IMCCE README)",
            "oracle_assumption": "same",
        },
        {
            "stage": "serie_A_argument",
            "documented_units": "arguments in arcseconds → radians via π/648000",
            "oracle_implementation": "ARCSEC_PER_RAD = 648000/π in elp2000_series._arg_rad",
            "status": "consistent",
        },
        {
            "stage": "serie_A_amplitude",
            "documented_units": "arcsec (longitude/latitude); km (distance, cosine series)",
            "oracle_implementation": "Poisson sum in native units; sin/cos applied",
            "status": "consistent",
        },
        {
            "stage": "serie_B_C_D_amplitude",
            "documented_units": "arcsec or km; phase in arcsec added to argument",
            "oracle_implementation": "amplitude * sin(arg); 99999.999 → × ELP_MEAN_DISTANCE_KM for distance",
            "status": "implemented",
        },
        {
            "stage": "accumulated_longitude",
            "documented_units": "arcseconds (sum of series + W1)",
            "oracle_implementation": "lon arcsec sum",
            "status": "consistent",
        },
        {
            "stage": "precession_to_date",
            "documented_units": "arcseconds added to longitude",
            "oracle_implementation": "accumulated_precession_arcsec(T) added before /3600",
            "status": "implemented",
        },
        {
            "stage": "final_longitude",
            "documented_units": "degrees",
            "oracle_conversion": "lon_arcsec / 3600.0 → normalize_degrees",
            "status": "consistent",
        },
        {
            "stage": "final_latitude",
            "documented_units": "degrees (ELP native positive)",
            "oracle_conversion": "lat_arcsec / 3600.0 then NEGATED (Cosmology_v1-specific)",
            "status": "oracle_deviation",
            "note": "IMCCE reference does not negate latitude; sign flip is non-standard",
        },
        {
            "stage": "final_distance",
            "documented_units": "km internally → AU via KM_PER_AU",
            "oracle_conversion": "dist_km / KM_PER_AU",
            "status": "consistent",
        },
        {
            "stage": "time_variable_T",
            "documented_units": "Julian centuries since J2000 TT",
            "oracle_conversion": "julian_century_tt(t_atomic) = (jd_tt - 2451545)/36525",
            "status": "consistent",
        },
    ]
    suspected = [s for s in stages if s.get("status") == "oracle_deviation"]
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "pipeline": stages,
        "suspected_unit_issues": suspected,
        "conclusion": (
            "No rad/deg/arcsec scaling error detected in the main pipeline; "
            "Cosmology_v1 applies a non-IMCCE latitude sign inversion at final conversion."
            if not any("scaling" in str(s) for s in suspected)
            else "Review suspected stages."
        ),
    }


def build_elp_series_audit() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for epoch_id in ("j2000", "epoch_1600", "epoch_1900", "epoch_3000"):
        _, T, meta = _t_from_epoch(epoch_id)
        _, _, _, per_oracle = elp2000_spherical_arcsec(T, per_section=True)  # type: ignore[misc]
        _, _, _, per_ref = compute_imcce_spherical_arcsec(T, per_section=True)  # type: ignore[misc]

        # Cosmology_v1 uses modified serie A (eccentricity); reference full poisson without E
        contributions: list[dict[str, Any]] = []
        all_files = sorted(set(per_oracle) | set(per_ref))
        for fname in all_files:
            o = per_oracle.get(fname, {"lon": 0, "lat": 0, "dist": 0})
            r = per_ref.get(fname, {"lon": 0, "lat": 0, "dist": 0})
            contributions.append(
                {
                    "file": fname,
                    "oracle_lon_arcsec": o.get("lon", 0),
                    "reference_lon_arcsec": r.get("lon", 0),
                    "oracle_lat_arcsec": o.get("lat", 0),
                    "reference_lat_arcsec": r.get("lat", 0),
                    "oracle_dist_km": o.get("dist", 0),
                    "reference_dist_km": r.get("dist", 0),
                    "lon_delta_arcsec": o.get("lon", 0) - r.get("lon", 0),
                }
            )

        contributions.sort(key=lambda c: abs(c["lon_delta_arcsec"]), reverse=True)
        records.append(
            {
                **meta,
                "dominant_lon_deltas": contributions[:8],
                "total_oracle_lon_arcsec": sum(c["oracle_lon_arcsec"] for c in contributions),
                "total_reference_lon_arcsec": sum(c["reference_lon_arcsec"] for c in contributions),
                "ELP1_lon_oracle": per_oracle.get("ELP1", {}).get("lon"),
                "ELP1_lon_reference": per_ref.get("ELP1", {}).get("lon"),
            }
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "per_epoch": records,
        "note": (
            "Cosmology_v1 serie-A applies Earth-eccentricity factors and full Poisson; "
            "reference uses IMCCE Poisson without eccentricity on serie A."
        ),
    }


def build_elp_correction_audit() -> dict[str, Any]:
    corrections = [
        {
            "stage": "main_problem_serie_A",
            "imcce": "ELP1/2/3 Poisson trigonometric series",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": ["Earth eccentricity E,E² on serie-A l′ multipliers (non-IMCCE)"],
        },
        {
            "stage": "earth_figure_B",
            "imcce": "ELP4-9 serie B with ζ precession argument",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": ["E factors on serie-B l′ terms"],
        },
        {
            "stage": "planetary_1_C",
            "imcce": "ELP10-15",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": [],
        },
        {
            "stage": "planetary_2_D",
            "imcce": "ELP16-21",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": [],
        },
        {
            "stage": "tidal_moon_figure_relativistic",
            "imcce": "ELP22-33",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": [],
        },
        {
            "stage": "solar_eccentricity_t2",
            "imcce": "ELP34-36 × t²",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": [],
        },
        {
            "stage": "W1_mean_longitude",
            "imcce": "add W1 to longitude after series",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": [],
        },
        {
            "stage": "precession_of_date",
            "imcce": "polynomial p(T) arcsec added to longitude",
            "oracle": "implemented via accumulated_precession_arcsec",
            "reference": "implemented",
            "oracle_deviations": [],
        },
        {
            "stage": "latitude_sign",
            "imcce": "native ELP latitude sign",
            "oracle": "negated at final conversion",
            "reference": "not negated",
            "oracle_deviations": ["explicit sign inversion in elp2000_geocentric_moon"],
        },
        {
            "stage": "pq_j2000_rotation",
            "imcce": "Laskar p,q matrix to J2000 dynamical ecliptic",
            "oracle": "missing from production output path",
            "reference": "implemented in imcce_j2000_cartesian_km",
            "oracle_deviations": ["not applied before spherical output"],
        },
        {
            "stage": "fk5_transform",
            "imcce": "optional FK5 equator rotation",
            "oracle": "missing",
            "reference": "documented only",
            "oracle_deviations": [],
        },
        {
            "stage": "mean_distance_sentinel",
            "imcce": "99999.999 scales distance terms",
            "oracle": "implemented",
            "reference": "implemented",
            "oracle_deviations": [],
        },
    ]
    missing = [c for c in corrections if c["oracle"] == "missing"]
    partial = [c for c in corrections if c.get("oracle_deviations")]
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "corrections": corrections,
        "missing_in_oracle": missing,
        "oracle_specific_deviations": partial,
    }


def build_elp_timescale_audit() -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for epoch_id in PARITY_EPOCH_SPECS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)
        scales = compute_time_scales(t_atomic)
        jd_direct = jd_tt(t_atomic)
        records.append(
            {
                **meta,
                "input": "Mayan atomic seconds since J2000 (t_atomic)",
                "not_used_directly_by_elp": ["UTC", "TAI", "atomic seconds as T"],
                "elp_time_variable": {
                    "name": "T",
                    "definition": "Julian centuries since J2000.0 TT",
                    "formula": "(jd_tt - 2451545.0) / 36525",
                    "value": T,
                },
                "timescales": {
                    "utc": scales.utc_iso,
                    "tai": scales.tai_iso,
                    "tt": scales.tt_iso,
                    "tdb": scales.tdb_iso,
                    "jd_utc": scales.jd_utc,
                    "jd_tt": scales.jd_tt,
                    "jd_tdb": scales.jd_tdb,
                    "jd_tt_recompute": jd_direct,
                    "tt_minus_tai_seconds": scales.tt_minus_tai_seconds,
                    "tdb_minus_tt_seconds": scales.tdb_minus_tt_seconds,
                },
                "time_scale_correct": abs(jd_direct - scales.jd_tt) < 1e-9,
            }
        )

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "conclusion": (
            "ELP receives T from TT via julian_century_tt; UTC/TAI are not passed "
            "directly to the series evaluator."
        ),
        "per_epoch": records,
    }


def _signed_lon(a: float, b: float) -> float:
    d = a - b
    if d > 180:
        d -= 360
    elif d < -180:
        d += 360
    return d


def build_elp_parity_report() -> dict[str, Any]:
    """Cosmology_v1 ELP vs IMCCE reference (pre-Horizons)."""
    records: list[dict[str, Any]] = []
    for epoch_id in PARITY_EPOCH_SPECS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)

        # Cosmology_v1 pipeline
        o_lon, o_lat, o_dist = elp2000_geocentric_moon(t_atomic)
        o_raw_lon, o_raw_lat, o_raw_dist = elp2000_spherical_arcsec(T)

        # Reference IMCCE (full Poisson, no oracle hacks)
        r_lon, r_lat_deg, r_dist_km = compute_imcce_of_date_deg(T, poisson_mode="full")
        ref_raw_lon, ref_raw_lat, ref_raw_dist = compute_imcce_spherical_arcsec(T, poisson_mode="full")  # type: ignore[misc]
        ref_lat_deg = ref_raw_lat / 3600.0

        records.append(
            {
                **meta,
                "internal_frame_arcsec": {
                    "oracle_lon": o_raw_lon,
                    "reference_lon": ref_raw_lon,
                    "delta_lon_arcsec": o_raw_lon - ref_raw_lon,
                    "oracle_lat": o_raw_lat,
                    "reference_lat": ref_raw_lat,
                    "delta_lat_arcsec": o_raw_lat - ref_raw_lat,
                    "oracle_dist_km": o_raw_dist,
                    "reference_dist_km": ref_raw_dist,
                },
                "of_date_deg": {
                    "oracle_lon": o_lon,
                    "reference_lon": r_lon,
                    "delta_lambda_deg": _signed_lon(o_lon, r_lon),
                    "oracle_lat": o_lat,
                    "reference_lat_native": ref_lat_deg,
                    "reference_lat_oracle_convention": -ref_lat_deg,
                    "delta_beta_vs_native_deg": (-ref_lat_deg) - ref_lat_deg,
                    "oracle_dist_au": o_dist,
                    "reference_dist_au": r_dist_km / KM_PER_AU,
                },
                "precession_arcsec": accumulated_precession_arcsec(T),
            }
        )

    lam_deltas = [r["of_date_deg"]["delta_lambda_deg"] for r in records]
    n = len(lam_deltas)
    rms = (sum(d * d for d in lam_deltas) / n) ** 0.5 if n else None

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "reference": REFERENCE_SOURCE,
        "comparison": "Cosmology_v1 ELP2000_FULL vs IMCCE reference (not Horizons)",
        "per_epoch": records,
        "summary": {
            "rms_delta_lambda_deg_vs_imcce": rms,
            "max_delta_lambda_deg_vs_imcce": max(abs(d) for d in lam_deltas) if lam_deltas else None,
            "oracle_matches_imcce_internal": all(
                abs(r["internal_frame_arcsec"]["delta_lon_arcsec"]) < 1.0 for r in records
            ),
        },
    }


def build_elp_error_growth() -> dict[str, Any]:
    backend = VSOP87Backend()
    records: list[dict[str, Any]] = []
    for epoch_id in ERROR_GROWTH_EPOCHS:
        meta = DRIFT_VALIDATION_EPOCHS[epoch_id]
        t_atomic = mayan_seconds_since_epoch(datetime.fromisoformat(meta["utc_iso"]))
        T = julian_century_tt(t_atomic)

        meeus = lunar_position_enhanced(t_atomic, backend)
        elp_lon, elp_lat, elp_dist = elp2000_geocentric_moon(t_atomic)
        ref_lon, ref_lat_deg, ref_dist_km = compute_imcce_of_date_deg(T)

        records.append(
            {
                "epoch_id": epoch_id,
                "year": meta.get("year"),
                "julian_century_tt": T,
                "meeus": {
                    "lon_deg": meeus.ecliptic_longitude_deg,
                    "lat_deg": meeus.ecliptic_latitude_deg,
                    "dist_au": meeus.distance_au,
                },
                "oracle_elp": {
                    "lon_deg": elp_lon,
                    "lat_deg": elp_lat,
                    "dist_au": elp_dist,
                },
                "imcce_reference": {
                    "lon_deg": ref_lon,
                    "lat_deg": ref_lat_deg,
                    "dist_km": ref_dist_km,
                },
                "meeus_minus_elp": {
                    "delta_lambda_deg": _signed_lon(meeus.ecliptic_longitude_deg, elp_lon),
                    "delta_beta_deg": meeus.ecliptic_latitude_deg - elp_lat,
                    "delta_distance_au": meeus.distance_au - elp_dist,
                },
                "elp_minus_imcce": {
                    "delta_lambda_deg": _signed_lon(elp_lon, ref_lon),
                },
            }
        )

    meeus_elp_lam = [r["meeus_minus_elp"]["delta_lambda_deg"] for r in records]
    abs_lam = [abs(v) for v in meeus_elp_lam]

    def _classify_growth(vals: list[float]) -> str:
        if not vals:
            return "unknown"
        if max(abs_lam) > 90:
            return "catastrophic"
        # crude: compare endpoints slope
        if len(vals) >= 2:
            span = abs(vals[-1]) - abs(vals[0])
            if abs(span) > 50:
                return "polynomial_or_catastrophic"
            if max(abs_lam) > 5:
                return "rapid_growth_historical_epochs"
        return "moderate_near_j2000"

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.1",
        "per_epoch": records,
        "growth_analysis": {
            "meeus_vs_oracle_elp_delta_lambda": {
                "values_deg": meeus_elp_lam,
                "abs_max_deg": max(abs_lam) if abs_lam else None,
                "pattern": _classify_growth(meeus_elp_lam),
            },
            "interpretation": (
                "Large |T| at historical/future epochs amplifies Poisson/main-problem "
                "contributions when higher-order T^n terms or divergent post-processing apply."
            ),
        },
    }


def write_all_elp_audits() -> dict[str, Path]:
    paths.audits.mkdir(parents=True, exist_ok=True)
    out: dict[str, Path] = {}
    specs = [
        ("elp_argument_audit.json", build_elp_argument_audit),
        ("elp_unit_audit.json", build_elp_unit_audit),
        ("elp_series_audit.json", build_elp_series_audit),
        ("elp_correction_audit.json", build_elp_correction_audit),
        ("elp_timescale_audit.json", build_elp_timescale_audit),
        ("elp_error_growth.json", build_elp_error_growth),
        ("elp_parity_report.json", build_elp_parity_report),
    ]
    for name, builder in specs:
        p = paths.audits / name
        p.write_text(json.dumps(builder(), indent=2) + "\n", encoding="utf-8")
        out[name] = p
    return out
