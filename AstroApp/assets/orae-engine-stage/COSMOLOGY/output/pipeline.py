"""Live output pipeline orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from COSMOLOGY.output.direct.collector import collect_direct_metrics
from COSMOLOGY.output.direct.serialize import direct_metrics_to_dict
from COSMOLOGY.output.derived.builder import build_derived_metrics
from COSMOLOGY.output.derived.serialize import derived_metrics_to_dict
from COSMOLOGY.output.direct.types import DirectMetrics
from COSMOLOGY.output.derived.types import DerivedMetrics
from COSMOLOGY.output.view_model.builder import ViewModel, build_view_model
from COSMOLOGY.output.view_model.serialize import view_model_to_dict

if TYPE_CHECKING:
    from COSMOLOGY.core.engine import CosmicEngine


@dataclass(frozen=True)
class LiveOutput:
    direct: DirectMetrics
    derived: DerivedMetrics
    view_model: ViewModel


def build_live_output(engine: CosmicEngine, t: float) -> LiveOutput:
    """
    Full COSMOLOGY UI pipeline at time t.

    Pure downstream layers after direct collection — no caching, no timers.
    """
    direct = collect_direct_metrics(engine, t)
    derived = build_derived_metrics(direct)
    view = build_view_model(direct, derived)
    return LiveOutput(direct=direct, derived=derived, view_model=view)


def live_output_to_dict(
    output: LiveOutput,
    *,
    include_direct: bool = False,
    include_derived: bool = False,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "pipeline": "cosmology_live_v1",
        "architecture": {
            "cosmology_ui": [
                "CosmicEngine",
                "DirectMetrics",
                "DerivedMetrics",
                "ViewModel",
                "UI",
            ],
            "calendar_build": [
                "CosmicEngine",
                "EVENT_RESOLVER",
                "EVENT_GRAPHS",
                "INDEXERS",
                "SYNTHESIZERS",
                "ARTIFACTS",
            ],
            "no_crossover": True,
        },
        "view_model": view_model_to_dict(output.view_model),
    }
    if include_direct:
        payload["direct_metrics"] = direct_metrics_to_dict(output.direct)
    if include_derived:
        payload["derived_metrics"] = derived_metrics_to_dict(output.derived)
    return payload
