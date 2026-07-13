"""Shared release consumer foundation (REL-2A)."""

from __future__ import annotations

from releng.common.hashing import sha256_file
from releng.common.lifecycle import PackagingResult, run_packaging
from releng.common.manifests import write_platform_package_manifest
from releng.common.snapshot import SnapshotError, SnapshotView, load_snapshot
from releng.common.validation import PackagingGateError, postflight, preflight

__all__ = [
    "PackagingGateError",
    "PackagingResult",
    "SnapshotError",
    "SnapshotView",
    "load_snapshot",
    "postflight",
    "preflight",
    "run_packaging",
    "sha256_file",
    "write_platform_package_manifest",
]
