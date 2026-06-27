"""Generate Phase 12.2 ELP transformation and observatory audit artifacts."""

from __future__ import annotations

from COSMOLOGY.accuracy.elp_validity_window import write_elp_validity_window
from COSMOLOGY.observatory.elp_correction_breakdown import write_elp_correction_breakdown
from COSMOLOGY.observatory.elp_golden_tests import write_elp_golden_validation
from COSMOLOGY.observatory.elp_transformation_ladder import write_elp_transformation_ladder


def write_all_phase12_2_audits() -> dict[str, str]:
    return {
        "elp_transformation_ladder.json": write_elp_transformation_ladder(),
        "elp_golden_validation.json": write_elp_golden_validation(),
        "elp_validity_window.json": write_elp_validity_window(),
        "elp_correction_breakdown.json": write_elp_correction_breakdown(),
    }


def main() -> None:
    for name, path in write_all_phase12_2_audits().items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
