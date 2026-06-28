"""
Orae Aevara embedded engine facade (Phase 25.1 / 25.2).

**Single production entry point:** ``python -m engine.query`` (stdin/stdout JSON).

Tauri, Android ``orae-engine``, iOS (future), and CLI tests must invoke only
``engine.query`` in release mode. Direct imports of ``engine.cosmology`` /
``engine.calendar`` are blocked outside an active query context when
``ORAE_PRODUCT_RUNTIME=release``.
"""

from engine.calendar import (
    get_calendar,
    get_calendar_month,
    get_calendar_now,
    get_calendar_registry,
    get_calendar_snapshot,
    get_zodiac_state,
    navigate_calendar_month,
    navigate_calendar_year,
)
from engine.cosmology import (
    get_cosmology_field_metadata,
    get_cosmology_live,
    get_cosmology_state,
)
from engine.runtime import get_health, product_runtime_mode
from engine.engine_version import (
    CERTIFIED_ARTIFACT_ID,
    ENGINE_CONTRACT_VERSION,
    ENGINE_IMPLEMENTATION_VERSION,
)

__all__ = [
    "get_health",
    "product_runtime_mode",
    "ENGINE_CONTRACT_VERSION",
    "ENGINE_IMPLEMENTATION_VERSION",
    "CERTIFIED_ARTIFACT_ID",
    "get_cosmology_state",
    "get_cosmology_live",
    "get_cosmology_field_metadata",
    "get_calendar",
    "get_calendar_now",
    "get_calendar_snapshot",
    "get_calendar_month",
    "get_calendar_registry",
    "get_zodiac_state",
    "navigate_calendar_month",
    "navigate_calendar_year",
]
