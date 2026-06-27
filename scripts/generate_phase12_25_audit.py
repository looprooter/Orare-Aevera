"""Generate Phase 12.25 ELP reference frame audit artifacts."""

from __future__ import annotations

from COSMOLOGY.observatory.elp_coordinate_lineage import write_elp_coordinate_lineage
from COSMOLOGY.observatory.elp_documentation_trace import write_elp_documentation_trace
from COSMOLOGY.observatory.elp_pq_audit import write_elp_pq_audit
from COSMOLOGY.observatory.elp_reference_frame_audit import write_elp_reference_frame_audit


def write_all_phase12_25_audits() -> dict[str, str]:
    return {
        "elp_reference_frame_audit.json": write_elp_reference_frame_audit(),
        "elp_documentation_trace.json": write_elp_documentation_trace(),
        "elp_pq_audit.json": write_elp_pq_audit(),
        "elp_coordinate_lineage.json": write_elp_coordinate_lineage(),
    }


def main() -> None:
    for name, path in write_all_phase12_25_audits().items():
        print(f"{name}: {path}")


if __name__ == "__main__":
    main()
