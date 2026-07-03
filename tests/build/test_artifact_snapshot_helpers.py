"""Unit tests for artifact snapshot helpers (no full build required)."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ArtifactSnapshotHelperTests(unittest.TestCase):
    def test_compare_snapshots_detects_wasm_mismatch(self) -> None:
        sys_path_added = False
        import sys

        audit_dir = str(ROOT / "scripts" / "audit")
        if audit_dir not in sys.path:
            sys.path.insert(0, audit_dir)
            sys_path_added = True
        try:
            from artifact_integrity_snapshot import compare_snapshots, snapshot_comparable
        finally:
            if sys_path_added:
                sys.path.remove(audit_dir)

        base = {
            "schema": "orae-artifact-snapshot/v1",
            "timestamp": "2026-01-01T00:00:00+00:00",
            "artifacts_root": "dist/artifacts",
            "wasm": {"sha256": "aaa", "size": 1},
            "frontend": {
                "tree_sha256": "fff",
                "file_count": 10,
                "entry_bundles": ["_expo/static/js/web/entry-abc.js"],
            },
            "desktop": {"tree_sha256": "ddd", "binary_sha256": "bbb"},
        }
        other = json.loads(json.dumps(base))
        other["wasm"]["sha256"] = "ccc"

        self.assertEqual(snapshot_comparable(base), snapshot_comparable(base))
        self.assertNotEqual(snapshot_comparable(base), snapshot_comparable(other))
        mismatches = compare_snapshots(base, other)
        self.assertTrue(any("wasm" in item for item in mismatches))


if __name__ == "__main__":
    unittest.main()
