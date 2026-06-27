"""View Model — presentation adapter (no astronomy, no engine)."""

from __future__ import annotations

from COSMOLOGY.output.view_model.builder import build_view_model
from COSMOLOGY.output.view_model.serialize import view_model_to_dict

__all__ = ["build_view_model", "view_model_to_dict"]
