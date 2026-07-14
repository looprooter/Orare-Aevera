"""Desktop shared helpers (REL-3A)."""

from __future__ import annotations

from releng.desktop.staging import (
    DesktopStagingError,
    stage_portable_tree,
    tree_fingerprint,
)

__all__ = [
    "DesktopStagingError",
    "stage_portable_tree",
    "tree_fingerprint",
]
