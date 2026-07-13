"""Release Snapshotter (REL-2A.5).

Records certified BUILD_GRAPH artifact state for REL-2 consumers.
Does not build, package, sign, or modify science.
"""

from __future__ import annotations

from releng.snapshot.create import (
    SnapshotterError,
    SnapshotterResult,
    create_snapshot,
    create_snapshot_id,
)

__all__ = [
    "SnapshotterError",
    "SnapshotterResult",
    "create_snapshot",
    "create_snapshot_id",
]
