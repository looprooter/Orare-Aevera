"""Generate Phase 12 audit artifacts."""

from __future__ import annotations

from COSMOLOGY.observatory.emb_validation import write_emb_validation_report
from COSMOLOGY.observatory.lunar_comparison import write_lunar_comparison_report
from COSMOLOGY.observatory.phase12_scientific_audit import (
    write_lunar_accuracy_history,
    write_phase12_scientific_audit,
)


def main() -> None:
    print(f"lunar_comparison: {write_lunar_comparison_report()}")
    print(f"emb_validation: {write_emb_validation_report()}")
    print(f"phase12_scientific_audit: {write_phase12_scientific_audit()}")
    print(f"lunar_accuracy_history: {write_lunar_accuracy_history()}")


if __name__ == "__main__":
    main()
