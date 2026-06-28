"""Serialize Derived Metrics."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from COSMOLOGY.output.derived.types import DerivedMetrics


def derived_metrics_to_dict(metrics: DerivedMetrics) -> dict[str, Any]:
    return {"layer": "derived_metrics", **asdict(metrics)}
