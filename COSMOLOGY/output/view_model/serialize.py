"""Serialize View Model."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from COSMOLOGY.output.view_model.builder import ViewModel


def view_model_to_dict(model: ViewModel) -> dict[str, Any]:
    return {"layer": "view_model", **asdict(model)}
