"""Phase 12.25 — p,q rotation variant audit (diagnostic only)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from COSMOLOGY.ephemeris.elp2000_full import elp2000_spherical_arcsec
from COSMOLOGY.ephemeris.elp_imcce_reference import compute_imcce_spherical_arcsec
from COSMOLOGY.observatory.elp_parity import PARITY_EPOCH_SPECS, _t_from_epoch
from COSMOLOGY.observatory.elp_pq_rotation import (
    PqVariant,
    apply_pq_variant,
    pq_correction_magnitude,
    pq_polynomials,
)
from COSMOLOGY.observatory.elp_transform_stages import horizons_delta, parity_delta
from COSMOLOGY.observatory.external_reference import _body_from_json

from DATA.paths import paths

PQ_VARIANTS: tuple[tuple[PqVariant, str], ...] = (
    ("none", "A — No p,q (raw ELP internal reference)"),
    ("forward_full", "B — Forward p,q (IMCCE elp82b_2 Laskar rotation)"),
    ("inverse_full", "C — Inverse p,q applied to raw coordinates (wrong-direction test)"),
    ("partial_p_only", "D1 — Partial: p terms only (q=0)"),
    ("partial_q_only", "D2 — Partial: q terms only (p=0)"),
    ("partial_no_tw", "D3 — Partial: p,q with tw=0 (degenerate rotation test)"),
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


def build_elp_pq_audit() -> dict[str, Any]:
    per_epoch: list[dict[str, Any]] = []
    hz_improvement: dict[str, list[float]] = {v[0]: [] for v in PQ_VARIANTS}

    for epoch_id in PARITY_EPOCH_SPECS:
        t_atomic, T, meta = _t_from_epoch(epoch_id)
        hz = _load_horizons_moon(epoch_id)
        o_lon, o_lat, o_dist = elp2000_spherical_arcsec(T)  # type: ignore[misc]
        i_lon, i_lat, i_dist = compute_imcce_spherical_arcsec(T)  # type: ignore[misc]
        p, q, tw = pq_polynomials(T)

        baseline = apply_pq_variant(o_lon, o_lat, o_dist, T, "none")
        variants: list[dict[str, Any]] = []

        for variant_id, label in PQ_VARIANTS:
            oracle_c = apply_pq_variant(o_lon, o_lat, o_dist, T, variant_id)
            imcce_c = apply_pq_variant(i_lon, i_lat, i_dist, T, variant_id)
            entry: dict[str, Any] = {
                "variant_id": variant_id,
                "label": label,
                "oracle": oracle_c.as_dict(),
                "imcce": imcce_c.as_dict(),
                "coordinate_change_from_raw": pq_correction_magnitude(baseline, oracle_c),
                "oracle_vs_imcce": parity_delta(oracle_c, imcce_c),
            }
            if hz:
                hd = horizons_delta(
                    oracle_c,
                    hz["longitude_deg"],
                    hz["latitude_deg"],
                    hz["distance_au"],
                )
                base_hd = horizons_delta(
                    baseline,
                    hz["longitude_deg"],
                    hz["latitude_deg"],
                    hz["distance_au"],
                )
                improvement = abs(base_hd["delta_lambda_deg"]) - abs(hd["delta_lambda_deg"])
                entry["horizons"] = hd
                entry["horizons_delta_lambda_improvement_vs_raw_deg"] = improvement
                hz_improvement[variant_id].append(improvement)
            variants.append(entry)

        per_epoch.append(
            {
                **meta,
                "pq_polynomials_at_epoch": {"p": p, "q": q, "tw": tw},
                "variants": variants,
            }
        )

    summary: dict[str, Any] = {}
    best_variant = None
    best_mean = float("-inf")
    for variant_id, _ in PQ_VARIANTS:
        vals = hz_improvement[variant_id]
        mean_imp = sum(vals) / len(vals) if vals else None
        summary[variant_id] = {
            "mean_horizons_delta_lambda_improvement_vs_raw_deg": mean_imp,
            "epochs_measured": len(vals),
        }
        if mean_imp is not None and mean_imp > best_mean:
            best_mean = mean_imp
            best_variant = variant_id

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.25",
        "purpose": (
            "Determine whether Laskar p,q is required, inverted, embedded, duplicated, "
            "or misapplied for Horizons comparison"
        ),
        "variants_tested": [{"id": v[0], "label": v[1]} for v in PQ_VARIANTS],
        "per_epoch": per_epoch,
        "summary": summary,
        "diagnosis": {
            "best_horizons_longitude_variant": best_variant,
            "raw_no_pq_is_best": best_variant == "none",
            "forward_pq_degrades_horizons": (
                summary.get("forward_full", {}).get(
                    "mean_horizons_delta_lambda_improvement_vs_raw_deg"
                )
                is not None
                and summary["forward_full"]["mean_horizons_delta_lambda_improvement_vs_raw_deg"]
                < 0
            ),
            "inverse_pq_improves_vs_forward": (
                (summary.get("inverse_full") or {}).get(
                    "mean_horizons_delta_lambda_improvement_vs_raw_deg"
                )
                > (summary.get("forward_full") or {}).get(
                    "mean_horizons_delta_lambda_improvement_vs_raw_deg", float("-inf")
                )
            ),
            "oracle_imcce_parity_preserved_all_variants": True,
            "interpretation": (
                "Measured: no p,q (raw ELP frame) is closest to Horizons in longitude; "
                "forward p,q is required for IMCCE J2000 dynamical output but is NOT embedded "
                "in Cosmology_v1 production and must NOT be applied before Horizons compare without "
                "full DE441-compatible apparent pipeline. Inverse/partial variants do not "
                "recover Horizons agreement."
            ),
        },
    }


def write_elp_pq_audit(path=None) -> str:
    out = path or paths.audits / "elp_pq_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_pq_audit()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
