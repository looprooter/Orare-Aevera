"""Tests for release.lock.json authority (Phase 5M-2)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class ReleaseLockTests(unittest.TestCase):
    def test_release_id_changes_with_identity_tuple(self) -> None:
        from buildlib.release_lock import compute_release_id

        base = {
            "source": {"git_commit": "abc123"},
            "frontend": {
                "dist_tree_sha256": "a" * 64,
                "entry_bundle_sha256": "b" * 64,
            },
            "tauri": {"cargo_binary_sha256": "c" * 64},
            "freeze_lock_sha256": "d" * 64,
            "wasm": {"engine_sha256": "e" * 64},
        }
        first = compute_release_id(base)

        changed = json.loads(json.dumps(base))
        changed["wasm"]["engine_sha256"] = "f" * 64
        second = compute_release_id(changed)

        self.assertNotEqual(first, second)
        self.assertEqual(len(first), 64)

    def test_signature_prefix(self) -> None:
        from buildlib.release_lock import SIGNATURE_PREFIX, sign_release_lock

        record = {
            "schema": "orae-release-lock/v1",
            "source": {"git_commit": "abc123", "build_timestamp": "ignored"},
            "freeze_lock_sha256": "d" * 64,
            "wasm": {"engine_sha256": "e" * 64},
            "frontend": {
                "dist_tree_sha256": "a" * 64,
                "entry_bundle_sha256": "b" * 64,
            },
            "tauri": {"cargo_binary_sha256": "c" * 64},
            "parity": {
                "exe_embed_matches_frontend_export": True,
                "frontend_wasm_matches_canonical": True,
                "manifests_aligned": True,
            },
        }
        signature = sign_release_lock(record)
        self.assertTrue(signature.startswith(SIGNATURE_PREFIX))

    def test_build_project_references_release_lock(self) -> None:
        text = (ROOT / "scripts" / "build" / "build_project.py").read_text(encoding="utf-8")
        self.assertIn("assemble_release_lock", text)
        self.assertIn("assert_release_lock", text)
        self.assertIn("BUILD_PROJECT_OK", text)


if __name__ == "__main__":
    unittest.main()
