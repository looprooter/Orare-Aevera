"""CALENDAR — deterministic structure compiler over Cosmology_v1."""

from __future__ import annotations

import importlib
import sys

from CALENDAR.models.calendar_live import CalendarV1Builder, CALENDAR_MODEL_ID
from CALENDAR.events.resolver import BoundaryEvent, EventResolver

# Windows: legacy `CALENDAR.API` imports alias the `CALENDAR.api` package (case-only diff).
_api_pkg = importlib.import_module("CALENDAR.api")
sys.modules.setdefault("CALENDAR.API", _api_pkg)
for _sub in ("CalendarQueryAPI", "month_panel", "panel_enrichment", "navigation"):
    _mod = importlib.import_module(f"CALENDAR.api.{_sub}")
    sys.modules.setdefault(f"CALENDAR.API.{_sub}", _mod)

__all__ = [
    "CALENDAR_MODEL_ID",
    "BoundaryEvent",
    "CalendarV1Builder",
    "EventResolver",
]
