"""Phase 18D.3 — artifact mode compute-free guardrails (dev / test)."""

from __future__ import annotations

import threading
from contextlib import contextmanager
from typing import Iterator

_FORBIDDEN_SUBSTRINGS = (
    "indexer",
    "swas_reconciler",
    "calendar_live",
    "projection.month_projection",
    "projection.panel_projection",
    "build_month_panel",
    "render_month_panel",
    "load_cache_from_graphs",
    "build_compiled_cache",
)


class ArchitectureViolationError(RuntimeError):
    """Raised when artifact mode triggers a forbidden computation path."""


_purity_active = threading.local()


def artifact_purity_enabled() -> bool:
    return bool(getattr(_purity_active, "enabled", False))


def set_artifact_purity_enabled(enabled: bool) -> None:
    _purity_active.enabled = enabled


@contextmanager
def artifact_purity_guard() -> Iterator[None]:
    """Activate artifact purity enforcement for the current thread."""
    previous = getattr(_purity_active, "enabled", False)
    _purity_active.enabled = True
    try:
        yield
    finally:
        _purity_active.enabled = previous


def assert_artifact_compute_free(operation: str) -> None:
    """Raise when a forbidden operation is attempted during artifact purity."""
    if not artifact_purity_enabled():
        return
    lower = operation.lower()
    for token in _FORBIDDEN_SUBSTRINGS:
        if token in lower:
            raise ArchitectureViolationError(
                f"Artifact mode is compute-free only — forbidden: {operation!r}"
            )


def assert_no_forbidden_modules_loaded(module_names: tuple[str, ...]) -> list[str]:
    """Return module name substrings that indicate forbidden imports are loaded."""
    violations: list[str] = []
    for name in module_names:
        lower = name.lower()
        for token in _FORBIDDEN_SUBSTRINGS:
            if token.replace(".", "/") in lower or token in lower:
                violations.append(name)
                break
    return violations
