"""Backward-compatible re-exports — grouping lives in DYNAMIC_CYCLE_INDEXER."""

from CALENDAR.indexer.dynamic.instances import EventInterval
from CALENDAR.indexer.dynamic.indexer import partition_events

__all__ = ["EventInterval", "partition_events"]
