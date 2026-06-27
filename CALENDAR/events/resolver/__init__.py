"""EVENT_RESOLVER — boundary solver over Cosmology_v1 state."""

from CALENDAR.events.resolver.event_definition import RESOLVER_VERSION, BoundaryEvent
from CALENDAR.events.resolver.resolver import EventResolver, default_state_fn
from CALENDAR.events.resolver.solver import BracketError, SolveResult, bisection, solve_root

__all__ = [
    "RESOLVER_VERSION",
    "BoundaryEvent",
    "BracketError",
    "EventResolver",
    "SolveResult",
    "bisection",
    "default_state_fn",
    "solve_root",
]
