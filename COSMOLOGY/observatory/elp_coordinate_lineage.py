"""Phase 12.25 — explicit ELP coordinate lineage from series to Horizons compare."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.observatory.elp_parity import _t_from_epoch
from COSMOLOGY.observatory.elp_transform_stages import (
    STAGE_IDS,
    STAGE_LABELS,
    compute_transformation_ladder,
    correction_magnitude,
    horizons_delta,
)
from COSMOLOGY.observatory.external_reference import _body_from_json

from DATA.paths import paths

LINEAGE_TRANSITIONS: tuple[dict[str, Any], ...] = (
    {
        "from": "published_elp2000_82b_series",
        "to": "oracle_stage_0_raw_elp",
        "mathematical_operation": (
            "Sum ELP1–ELP36 series + W1; Delaunay/planetary arguments at T; "
            "Poisson factors t^n; output λ,β in arcsec, r in km"
        ),
        "frame_before": "Theory-defined ELP2000-82B reference frame (Chapront)",
        "frame_after": "ELP_INTERNAL_REFERENCE (same frame, evaluated)",
        "oracle_module": "COSMOLOGY/ephemeris/elp2000_full.py: elp2000_spherical_arcsec",
        "expected_effect_size": "Full periodic main problem O(10⁴″); measured ELP1 ~24526″ at J2000",
    },
    {
        "from": "oracle_stage_0_raw_elp",
        "to": "oracle_stage_1_pq_rotation",
        "mathematical_operation": (
            "Spherical → Cartesian; Laskar p(T),q(T),tw rotation matrix; "
            "Cartesian → spherical"
        ),
        "frame_before": "ELP_INTERNAL_REFERENCE",
        "frame_after": "J2000_MEAN_DYNAMICAL_ECLIPTIC",
        "oracle_module": "COSMOLOGY/observatory/elp_transform_stages.py",
        "expected_effect_size": "O(10²–10³°) at J2000 — measured ~122° Δλ increment",
        "production_applied": False,
    },
    {
        "from": "oracle_stage_1_pq_rotation",
        "to": "oracle_stage_2_precession",
        "mathematical_operation": (
            "J2000 ecliptic vector → equatorial J2000 → IAU 2006 precession → "
            "mean equatorial of date → mean ecliptic of date"
        ),
        "frame_before": "J2000_MEAN_DYNAMICAL_ECLIPTIC",
        "frame_after": "MEAN_ECLIPTIC_OF_DATE (IAU 2006)",
        "oracle_module": "COSMOLOGY/astronomy/frame_transform.py + elp_transform_stages.py",
        "expected_effect_size": "O(10²″) at J2000 — measured sub-degree incremental",
        "production_applied": False,
    },
    {
        "from": "oracle_stage_2_precession",
        "to": "oracle_stage_3_nutation",
        "mathematical_operation": (
            "Mean ecliptic → mean equator → IAU 2000B nutation matrix → true equator → true ecliptic"
        ),
        "frame_before": "MEAN_ECLIPTIC_OF_DATE (IAU 2006)",
        "frame_after": "TRUE_ECLIPTIC_OF_DATE",
        "oracle_module": "COSMOLOGY/astronomy/frame_transform.py",
        "expected_effect_size": "O(10″) — measured sub-arcsec incremental at J2000",
        "production_applied": False,
    },
    {
        "from": "oracle_stage_3_nutation",
        "to": "oracle_stage_4_aberration",
        "mathematical_operation": "Add Meeus annual aberration_longitude_deg to λ (diagnostic hook)",
        "frame_before": "TRUE_ECLIPTIC_OF_DATE",
        "frame_after": "TRUE_ECLIPTIC_OF_DATE_WITH_ABERRATION",
        "oracle_module": "COSMOLOGY/astronomy/geometry.py",
        "expected_effect_size": "~20″ at J2000",
        "production_applied": False,
    },
    {
        "from": "oracle_stage_4_aberration",
        "to": "oracle_stage_5_apparent",
        "mathematical_operation": "Diagnostic terminus (no additional Cosmology_v1 transform)",
        "frame_before": "TRUE_ECLIPTIC_OF_DATE_WITH_ABERRATION",
        "frame_after": "ECLIPTIC_OF_DATE_APPARENT_DIAGNOSTIC",
        "expected_effect_size": "0 incremental",
        "production_applied": False,
    },
    {
        "from": "oracle_stage_0_raw_elp",
        "to": "oracle_production_elp2000_full",
        "mathematical_operation": (
            "Add accumulated_precession_arcsec(T) to λ; negate β; km→AU; "
            "tag MEAN_ECLIPTIC_OF_DATE — skips p,q"
        ),
        "frame_before": "ELP_INTERNAL_REFERENCE",
        "frame_after": "MEAN_EQUINOX_OF_DATE (ELP precession polynomial)",
        "oracle_module": "COSMOLOGY/ephemeris/elp2000_full.py: elp2000_geocentric_moon",
        "expected_effect_size": "Precession O(5029″/cy × T); at J2000 negligible",
        "production_applied": True,
    },
    {
        "from": "oracle_stage_5_apparent",
        "to": "horizons_de441_comparison",
        "mathematical_operation": "Observatory signed Δλ, Δβ, Δdistance vs frozen Horizons export",
        "frame_before": "ECLIPTIC_OF_DATE_APPARENT_DIAGNOSTIC",
        "frame_after": "ECLIPTIC_OF_DATE (Horizons DE441 apparent)",
        "oracle_module": "COSMOLOGY/observatory/crosscheck.py",
        "expected_effect_size": "Phase 12.2 J2000: ~124° Δλ at stage 5; ~1.82° at stage 0",
    },
)


def _load_horizons_moon(epoch_id: str) -> dict[str, float] | None:
    from COSMOLOGY.observatory.elp_parity import PARITY_EPOCH_SPECS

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


def build_elp_coordinate_lineage() -> dict[str, Any]:
    measured_j2000: dict[str, Any] = {}
    t_atomic, T, meta = _t_from_epoch("j2000")
    hz = _load_horizons_moon("j2000")
    lon, lat, dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
    ladder = compute_transformation_ladder(lon, lat, dist, T, t_atomic)

    prev = None
    stage_chain: list[dict[str, Any]] = []
    for sid in STAGE_IDS:
        stage = ladder[sid]
        rec: dict[str, Any] = {
            "stage_id": sid,
            "label": STAGE_LABELS[sid],
            "coordinates": stage.as_dict(),
        }
        if prev:
            rec["incremental_from_previous"] = correction_magnitude(prev, stage)
        if hz:
            rec["horizons_delta"] = horizons_delta(
                stage, hz["longitude_deg"], hz["latitude_deg"], hz["distance_au"]
            )
        stage_chain.append(rec)
        prev = stage

    measured_j2000 = {"epoch": meta, "stage_chain": stage_chain}

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.25",
        "purpose": "Explicit coordinate system transition map from published series to Horizons",
        "lineage": list(LINEAGE_TRANSITIONS),
        "stage_order": list(STAGE_IDS),
        "measured_j2000_lineage": measured_j2000,
        "logical_chain_summary": (
            "Published ELP series → Stage 0 (ELP ref) → [Production: +ELP precession, no p,q] "
            "OR [Audit: Stage 1 p,q → Stage 2 IAU precession → Stage 3 nutation → "
            "Stage 4 aberration → Stage 5] → Horizons compare"
        ),
        "measured_conclusion": (
            "Horizons comparison is only meaningful at Stage 0 without misapplied p,q; "
            "production path uses ELP accumulated precession instead of IMCCE full Cartesian chain"
        ),
    }


def write_elp_coordinate_lineage(path=None) -> str:
    out = path or paths.audits / "elp_coordinate_lineage.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_coordinate_lineage()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
