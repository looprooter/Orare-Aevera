#!/usr/bin/env python3
"""Generate Phase 10 barycentric audit artifacts."""

from __future__ import annotations

from COSMOLOGY.accuracy.barycentric_accuracy_history import write_barycentric_accuracy_history
from COSMOLOGY.observatory.barycentric_validation import write_barycentric_validation_report


def main() -> None:
    print(f"barycentric_validation: {write_barycentric_validation_report()}")
    print(f"barycentric_accuracy_history: {write_barycentric_accuracy_history()}")


if __name__ == "__main__":
    main()
