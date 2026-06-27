#!/usr/bin/env python3
"""Generate Phase 7 audit artifacts."""

from __future__ import annotations

from COSMOLOGY.accuracy.planetary_audit import write_planetary_audit
from COSMOLOGY.accuracy.report import write_accuracy_artifacts
from COSMOLOGY.observatory.vector_validation import write_vector_validation_report


def main() -> None:
    print(f"planetary_audit: {write_planetary_audit()}")
    try:
        print(f"vector_validation: {write_vector_validation_report()}")
    except Exception as exc:
        print(f"vector_validation skipped: {exc}")
    paths = write_accuracy_artifacts()
    for k, v in paths.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
