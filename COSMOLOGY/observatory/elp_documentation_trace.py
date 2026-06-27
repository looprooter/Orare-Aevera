"""Phase 12.25 — IMCCE documentation traceability map (evidence only)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from DATA.paths import paths

# Evidence-backed quantity map — no speculation beyond bundled README + Cosmology_v1 code
QUANTITY_TRACE: tuple[dict[str, Any], ...] = (
    {
        "quantity": "Fundamental arguments D, LP, L, F",
        "source_document": "DATA/reference/elp82b/README; Chapront A&A 124, 50 (1983)",
        "source_equation": "Delaunay arguments as polynomials in T (Julian centuries from J2000)",
        "oracle_implementation": "COSMOLOGY/ephemeris/elp2000_series.py: compute_delaunay_arguments",
        "coordinate_interpretation": "Angular arguments in arcseconds for series evaluation; not output coordinates",
        "imcce_elp82b_claim": "Arguments from ELP 2000-85 semi-analytical theory (README line 28-29)",
    },
    {
        "quantity": "ELP auxiliary arguments W1, W2, W3, T, OBP",
        "source_document": "DATA/reference/elp82b/README; VI/79 coefficient headers",
        "source_equation": "W1 added to longitude after series sum (Chapront notice)",
        "oracle_implementation": "COSMOLOGY/ephemeris/elp2000_series.py: compute_elp_arguments; W1 added in elp2000_spherical_arcsec",
        "coordinate_interpretation": "W1 is mean longitude offset in arcsec within ELP reference frame",
        "imcce_elp82b_claim": "Mean longitude component after periodic series (elp82b_2 family)",
    },
    {
        "quantity": "Longitude periodic series (ELP1, ELP4-36 lon terms)",
        "source_document": "DATA/reference/elp82b/README file summary; CDS VI/79",
        "source_equation": "Sum of sin/cos terms × Poisson coefficients in T",
        "oracle_implementation": "COSMOLOGY/ephemeris/elp2000_full.py: elp2000_spherical_arcsec; elp2000_series eval_serie_*",
        "coordinate_interpretation": "Arcseconds in ELP internal reference longitude",
        "imcce_elp82b_claim": "Units arcsecond for longitude (README lines 47-50)",
    },
    {
        "quantity": "Latitude periodic series",
        "source_document": "DATA/reference/elp82b/README",
        "source_equation": "Sum of sin terms in arcseconds",
        "oracle_implementation": "elp2000_spherical_arcsec lat accumulation",
        "coordinate_interpretation": "Arcseconds; native ELP latitude sign (positive)",
        "imcce_elp82b_claim": "Units arcsecond for latitude (README lines 47-50)",
        "oracle_deviation": "elp2000_geocentric_moon negates latitude at export (non-IMCCE)",
    },
    {
        "quantity": "Distance periodic series",
        "source_document": "DATA/reference/elp82b/README",
        "source_equation": "km; sentinel 99999.999 × ELP_MEAN_DISTANCE_KM",
        "oracle_implementation": "elp2000_series eval_serie_b/c/d distance_term; ELP_MEAN_DISTANCE_KM constant",
        "coordinate_interpretation": "Geocentric distance km",
        "imcce_elp82b_claim": "Units kilometer for distance (README lines 47-50)",
    },
    {
        "quantity": "Accumulated precession p(T)",
        "source_document": "Chapront notice (elp82b.ps — cited in README, not bundled); elp2000_series",
        "source_equation": "5029.0966″/cy × T + polynomial higher terms",
        "oracle_implementation": "COSMOLOGY/ephemeris/elp2000_series.py: accumulated_precession_arcsec",
        "coordinate_interpretation": "Added to longitude arcsec → mean equinox of date (ELP convention)",
        "imcce_elp82b_claim": "Precession to mean equinox of date via longitude offset (IMCCE standard output mode)",
        "oracle_production": "Applied in elp2000_geocentric_moon without p,q rotation",
    },
    {
        "quantity": "Laskar p, q rotation",
        "source_document": "README references elp82b.ps coordinate systems; imcce_j2000_cartesian_km",
        "source_equation": "p(T), q(T) polynomials; tw = 2√(1−p²−q²); 3×3 rotation to J2000 dynamical ecliptic",
        "oracle_implementation": (
            "COSMOLOGY/ephemeris/elp_imcce_reference.py: imcce_j2000_cartesian_km; "
            "COSMOLOGY/observatory/elp_transform_stages.py (audit stage 1); "
            "NOT applied in elp2000_geocentric_moon production path"
        ),
        "coordinate_interpretation": "Rotates ELP reference Cartesian → J2000 mean dynamical ecliptic",
        "imcce_elp82b_claim": "Fortran elp82b_2 applies p,q after series (README lines 55-58, coordinate notice)",
    },
    {
        "quantity": "FK5 equator rotation",
        "source_document": "Phase 12.1 elp_correction_audit.json (documented only in IMCCE notice)",
        "source_equation": "Optional FK5 rotation in elp82b_2 (not implemented in Cosmology_v1)",
        "oracle_implementation": "Not implemented",
        "coordinate_interpretation": "Would rotate dynamical ecliptic → FK5 if enabled",
        "imcce_elp82b_claim": "Optional in Fortran reference",
    },
    {
        "quantity": "Cosmology_v1 production output (ELP2000_FULL)",
        "source_document": "COSMOLOGY/ephemeris/elp2000_full.py docstrings",
        "source_equation": "internal arcsec + accumulated_precession; lat negated; frame tag MEAN_ECLIPTIC_OF_DATE",
        "oracle_implementation": "elp2000_geocentric_moon → compute_moon_state",
        "coordinate_interpretation": (
            "Claimed mean ecliptic of date via ELP precession polynomial only; "
            "does not match full IMCCE Cartesian post-chain"
        ),
        "imcce_elp82b_claim": "Full chain: series → p,q → (optional FK5) → precession for of-date",
    },
)


def build_elp_documentation_trace() -> dict[str, Any]:
    readme_path = paths.reference / "elp82b" / "README"
    readme_excerpt = ""
    if readme_path.is_file():
        readme_excerpt = readme_path.read_text(encoding="utf-8", errors="replace")[:1200]

    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "phase": "phase12.25",
        "purpose": "Map Cosmology_v1 ELP implementation to published IMCCE documentation (evidence only)",
        "bundled_imcce_sources": {
            "readme": str(readme_path),
            "coefficients": str(paths.reference / "elp82b"),
            "elp82b_ps_notice": "NOT bundled — cited in README as authoritative coordinate-system document",
            "fortran_reference": "elp82b_1.f / elp82b_2.f NOT bundled — algorithm ported to elp_imcce_reference.py",
        },
        "readme_excerpt": readme_excerpt,
        "quantity_trace": list(QUANTITY_TRACE),
        "explicit_answers": {
            "what_does_elp82b_2_claim_to_output": (
                "Per DATA/reference/elp82b/README: geocentric lunar longitude, latitude, and "
                "distance from summed ELP2000-82B series in arcsec/km; coordinate systems and "
                "post-processing (including p,q rotation to J2000 dynamical ecliptic and "
                "precession to mean equinox of date) are defined in the notice "
                "'Lunar solution ELP 2000-82B' (elp82b.ps). The README states Fortran subroutines "
                "elp82b_1/elp82b_2 compute ephemerides from the 36 series files."
            ),
            "what_does_oracle_currently_output": (
                "Experimental path ELP2000_FULL: elp2000_geocentric_moon returns geocentric "
                "ecliptic longitude/latitude (deg) and distance (AU) tagged MEAN_ECLIPTIC_OF_DATE. "
                "Internally: sum series + W1 in ELP reference frame, add accumulated_precession_arcsec "
                "to longitude, negate latitude, convert units. Does NOT apply p,q or FK5. "
                "Audit Stage 0 (elp2000_spherical_arcsec / compute_imcce_spherical_arcsec) is raw "
                "ELP reference frame before precession."
            ),
            "oracle_vs_imcce_implementation_gap": [
                "Production skips p,q J2000 rotation present in IMCCE Fortran post-chain",
                "Production applies ELP precession polynomial directly on internal longitude",
                "Cosmology_v1 negates latitude at export; IMCCE reference port does not",
                "Cosmology_v1 serie A/B apply Earth-eccentricity factors (non-Fortran, sub-arcsec at |T|<0.5)",
            ],
        },
        "references": [
            "Chapront-Touze M., Chapront J., Astron. Astrophys. 124, 50 (1983)",
            "Chapront-Touze M., Chapront J., Astron. Astrophys. 190, 342 (1988)",
            "CDS VI/79 — DATA/reference/elp82b/",
            "Phase 12.1 elp_parity_report.json — measured Cosmology_v1≈IMCCE at raw stage",
            "Phase 12.2 elp_transformation_ladder.json — measured frame ladder",
        ],
        "disclaimer": (
            "elp82b.ps full text is not in the Cosmology_v1 repository; statements about Fortran "
            "output modes derive from README citations and measured parity audits, not speculation."
        ),
    }


def write_elp_documentation_trace(path=None) -> str:
    out = path or paths.audits / "elp_documentation_trace.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = build_elp_documentation_trace()
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return str(out)
