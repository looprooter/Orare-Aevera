#!/usr/bin/env python3
"""Generate Phase 9 audit artifacts."""

from __future__ import annotations

from COSMOLOGY.accuracy.planetary_accuracy_history import write_planetary_accuracy_history
from COSMOLOGY.accuracy.planetary_audit import write_planetary_audit
from COSMOLOGY.accuracy.report import write_accuracy_artifacts
from COSMOLOGY.accuracy.velocity_stability import write_velocity_stability_report
from COSMOLOGY.observatory.vector_validation import write_vector_validation_report
from COSMOLOGY.reference.reproducibility import write_reproducibility_manifest
from COSMOLOGY.reference.validation_manifest import write_validation_manifest


def main() -> None:
    print(f"vector_validation: {write_vector_validation_report()}")
    print(f"planetary_accuracy_history: {write_planetary_accuracy_history()}")
    print(f"velocity_stability: {write_velocity_stability_report()}")
    paths = write_accuracy_artifacts()
    for k, v in paths.items():
        print(f"{k}: {v}")
    print(f"planetary_audit: {write_planetary_audit()}")
    print(f"validation_manifest: {write_validation_manifest()}")
    print(f"reproducibility: {write_reproducibility_manifest()}")


if __name__ == "__main__":
    main()
