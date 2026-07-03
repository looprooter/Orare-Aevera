#!/usr/bin/env python3
"""Generate Phase 11 drift validation audit artifacts."""

from __future__ import annotations

from COSMOLOGY.accuracy.barycentric_stability import write_barycentric_stability_report
from COSMOLOGY.accuracy.drift_audit import write_accuracy_envelope, write_drift_audit
from COSMOLOGY.accuracy.drift_curves import write_drift_curves
from COSMOLOGY.accuracy.emb_error_audit import write_emb_error_audit
from COSMOLOGY.accuracy.lunar_error_budget import write_lunar_error_budget
from COSMOLOGY.accuracy.phase11_history import (
    write_barycentric_accuracy_history_phase11,
    write_planetary_accuracy_history_phase11,
)
from COSMOLOGY.accuracy.scientific_validity import (
    write_scientific_validity_statement,
    write_validity_markdown,
)
from COSMOLOGY.reference.reproducibility import write_reproducibility_manifest
from COSMOLOGY.reference.validation_manifest import write_validation_manifest


def main() -> None:
    print(f"drift_audit: {write_drift_audit()}")
    print(f"accuracy_envelope: {write_accuracy_envelope()}")
    print(f"barycentric_stability: {write_barycentric_stability_report()}")
    print(f"emb_error_audit: {write_emb_error_audit()}")
    print(f"lunar_error_budget: {write_lunar_error_budget()}")
    curves = write_drift_curves()
    for name, path in curves.items():
        print(f"drift_curves/{name}: {path}")
    print(f"scientific_validity_statement: {write_scientific_validity_statement()}")
    print(f"PHASE11_VALIDITY.md: {write_validity_markdown()}")
    print(f"planetary_accuracy_history: {write_planetary_accuracy_history_phase11()}")
    print(f"barycentric_accuracy_history: {write_barycentric_accuracy_history_phase11()}")
    print(f"validation_manifest: {write_validation_manifest()}")
    print(f"reproducibility: {write_reproducibility_manifest()}")


if __name__ == "__main__":
    main()
