"""
Phase 13 — calendar provider interface.

Single authority for which calendar bundle consumers read.
UI and services consume CalendarProvider — not live/artifact mode switches.
"""

from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from CALENDAR.models.calendar_version import CalendarVersion
from CALENDAR.state.cache import CalendarCache


@runtime_checkable
class CalendarProvider(Protocol):
  """
  Read-only calendar data surface.

  Providers supply month panels and identity metadata.
  They do NOT recompute SWAS or run indexing at request time
  (live backend compiles once; artifact backend loads precomputed data).
  """

  @property
  def version(self) -> CalendarVersion:
    """Resolved calendar identity for this provider instance."""

  @property
  def source_kind(self) -> str:
    """'live' | 'artifact' — diagnostic label only."""

  @property
  def cache(self) -> CalendarCache:
    """Indexer + dynamic registry cache (Layer 1 truth)."""

  def get_month_panel(self, zodiac_window_index: int) -> dict[str, Any]:
    """Month panel for one zodiac window."""

  def version_metadata(self) -> dict[str, Any]:
    """Version + provenance metadata for diagnostics."""
