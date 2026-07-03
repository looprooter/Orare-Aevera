"""Phase 27C.5 — production frontend bundle purity scanner."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from buildlib.artifact_scan import scan_ui_bundle_strict


@dataclass
class FrontendPurityResult:
    ok: bool
    hits: list[str] = field(default_factory=list)


def scan_frontend_dist(dist_dir: Path, *, limit_files: int | None = None) -> FrontendPurityResult:
    """Scan frontend/dist for forbidden dev transport strings (UI strict mode)."""
    del limit_files  # full-tree scan via artifact_scan authority
    scan = scan_ui_bundle_strict(dist_dir)
    return FrontendPurityResult(ok=scan.ok, hits=list(scan.forbidden_hits))
