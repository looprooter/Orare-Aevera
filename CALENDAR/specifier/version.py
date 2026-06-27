"""Calendar specification versioning — 3-axis calendar_vA-B-C model."""

from __future__ import annotations

from dataclasses import dataclass
import re

# ---------------------------------------------------------------------------
# Axis A — Cosmology engine
# ---------------------------------------------------------------------------
COSMOLOGY_ENGINE_ID = "cosmology_v1"

# ---------------------------------------------------------------------------
# Axis B — Event graph generation (resolver + graph evolution)
# Filesystem-safe: event_graph_v1-0 (not decimals)
# ---------------------------------------------------------------------------
EVENT_GRAPH_ID = "event_graph_v1-0"
EVENT_GRAPH_REVISION = "0"

# ---------------------------------------------------------------------------
# Axis C — Calendar specification (rules + alignment)
# calendar_v1-0-1 = Phase 9.5 alignment constraints added (no graph/cosmology change)
# calendar_v1-0-0 = Phase 9 initial grammar
# ---------------------------------------------------------------------------
CALENDAR_SPEC_ID = "calendar_v1-0-1"
PREVIOUS_CALENDAR_SPEC_ID = "calendar_v1-0-0"
CALENDAR_SPEC_REVISION = "1"

# Legacy string used in EVENT_GRAPHS metadata and builder config (Phase 3–8).
LEGACY_CALENDAR_MODEL_ID = "calendar_v1.0"

_VERSION_PATTERN = re.compile(
    r"^calendar_v(?P<engine>\d+)-(?P<graph>\d+)-(?P<spec>\d+)$"
)

_EVENT_GRAPH_PATTERN = re.compile(
    r"^event_graph_v(?P<engine>\d+)-(?P<graph>\d+)$"
)


@dataclass(frozen=True)
class CalendarSpecVersion:
    """
    Parsed calendar specification token: calendar_vA-B-C.

    A = cosmology engine major version
    B = event graph generation revision
    C = calendar specification revision
    """

    engine: int
    event_graph: int
    spec: int

    @property
    def spec_id(self) -> str:
        return f"calendar_v{self.engine}-{self.event_graph}-{self.spec}"

    def is_compatible_with_graph(self, cosmology_engine: str, event_graph_revision: int) -> bool:
        expected_engine = cosmology_engine.removeprefix("cosmology_v")
        try:
            return int(expected_engine) == self.engine and event_graph_revision == self.event_graph
        except ValueError:
            return False


@dataclass(frozen=True)
class EventGraphVersion:
    """Parsed event graph token: event_graph_vA-B."""

    engine: int
    graph: int

    @property
    def graph_id(self) -> str:
        return f"event_graph_v{self.engine}-{self.graph}"


def parse_spec_id(spec_id: str) -> CalendarSpecVersion:
    match = _VERSION_PATTERN.match(spec_id)
    if not match:
        raise ValueError(f"invalid calendar spec id: {spec_id!r}")
    return CalendarSpecVersion(
        engine=int(match.group("engine")),
        event_graph=int(match.group("graph")),
        spec=int(match.group("spec")),
    )


def parse_event_graph_id(graph_id: str) -> EventGraphVersion:
    match = _EVENT_GRAPH_PATTERN.match(graph_id)
    if not match:
        raise ValueError(f"invalid event graph id: {graph_id!r}")
    return EventGraphVersion(
        engine=int(match.group("engine")),
        graph=int(match.group("graph")),
    )


def format_spec_id(*, engine: int, event_graph: int, spec: int) -> str:
    return f"calendar_v{engine}-{event_graph}-{spec}"


def format_event_graph_id(*, engine: int, graph: int) -> str:
    return f"event_graph_v{engine}-{graph}"


CURRENT_SPEC_VERSION = parse_spec_id(CALENDAR_SPEC_ID)
CURRENT_EVENT_GRAPH_VERSION = parse_event_graph_id(EVENT_GRAPH_ID)

# Revision history (documentation)
SPEC_REVISION_HISTORY: tuple[tuple[str, str], ...] = (
    ("calendar_v1-0-0", "Phase 9 — initial CALENDAR_SPECIFIER grammar"),
    ("calendar_v1-0-1", "Phase 9.5 — ALIGNMENT_SPECIFIER constraint contract"),
)
