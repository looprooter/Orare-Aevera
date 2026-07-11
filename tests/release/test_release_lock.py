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
            "cosmology": {"bundle_sha256": "g" * 64},
        }
        first = compute_release_id(base)

        changed = json.loads(json.dumps(base))
        changed["cosmology"]["bundle_sha256"] = "h" * 64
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
            "cosmology": {"bundle_sha256": "g" * 64},
            "frontend": {
                "dist_tree_sha256": "a" * 64,
                "entry_bundle_sha256": "b" * 64,
            },
            "tauri": {"cargo_binary_sha256": "c" * 64},
            "parity": {
                "exe_embed_matches_frontend_export": True,
                "frontend_wasm_matches_canonical": True,
                "frontend_cosmology_bundle_matches_canonical": True,
                "manifests_aligned": True,
            },
        }
        signature = sign_release_lock(record)
        self.assertTrue(signature.startswith(SIGNATURE_PREFIX))

    def test_verify_release_lock_script_exists(self) -> None:
        script = ROOT / "scripts" / "audit" / "verify_release_lock.py"
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        self.assertIn("validate_release_lock_for_launch", text)

    def test_launch_validation_rejects_missing_lock(self) -> None:
        from buildlib.release_lock import validate_release_lock_for_launch

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            exe = base / "OraeAevara.exe"
            exe.write_bytes(b"exe")
            errors = validate_release_lock_for_launch(base / "release.lock.json", exe_path=exe)
            self.assertTrue(any("release lock missing" in err for err in errors))

    def test_launch_validation_rejects_exe_sha_mismatch(self) -> None:
        from buildlib.release_provenance import write_fpr, write_ter
        from buildlib.release_lock import validate_release_lock_for_launch

        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            dist = base / "dist"
            entry_hex = "a" * 32
            entry_bundle = f"entry-{entry_hex}.js"
            js_dir = dist / "_expo" / "static" / "js" / "web"
            js_dir.mkdir(parents=True)
            (dist / "index.html").write_text(
                f'<script src="{entry_bundle}"></script>',
                encoding="utf-8",
            )
            (js_dir / entry_bundle).write_bytes(b"payload")

            # Minimal UAEC/unified inputs are not required for launch-only validation.
            write_fpr(dist, runtime_mode="release")
            exe = base / "OraeAevara.exe"
            exe.write_bytes(f"prefix-{entry_bundle}-suffix".encode("latin-1"))
            cargo_release = base / "target" / "release"
            cargo_release.mkdir(parents=True)
            fpr = json.loads((dist / ".orae-frontend-provenance.json").read_text(encoding="utf-8"))
            write_ter(exe, fpr, cargo_release_dir=cargo_release)

            lock_doc = {
                "schema": "orae-release-lock/v1",
                "source": {"git_commit": "abc"},
                "freeze_lock_sha256": "f" * 64,
                "wasm": {"engine_sha256": "e" * 64},
                "cosmology": {"bundle_sha256": "g" * 64},
                "frontend": {
                    "dist_tree_sha256": fpr["dist_tree_sha256"],
                    "entry_bundle_sha256": fpr["entry_bundle_sha256"],
                },
                "tauri": {
                    "cargo_binary_sha256": "0" * 64,
                    "embedded_entry_bundle": entry_bundle,
                    "embedded_frontend_tree_sha256": fpr["dist_tree_sha256"],
                },
                "parity": {
                    "exe_embed_matches_frontend_export": True,
                    "frontend_wasm_matches_canonical": True,
                    "frontend_cosmology_bundle_matches_canonical": True,
                    "manifests_aligned": True,
                },
            }
            from buildlib.release_lock import compute_release_id, sign_release_lock

            lock_doc["release_id"] = compute_release_id(lock_doc)
            lock_doc["release_lock_signature"] = sign_release_lock(lock_doc)
            lock_path = base / "release.lock.json"
            lock_path.write_text(json.dumps(lock_doc, indent=2), encoding="utf-8")

            errors = validate_release_lock_for_launch(lock_path, exe_path=exe)
            self.assertTrue(any("executable SHA mismatch" in err for err in errors))

    def test_build_project_references_release_lock(self) -> None:
        text = (ROOT / "scripts" / "build" / "build_project.py").read_text(encoding="utf-8")
        self.assertIn("assemble_release_lock", text)
        self.assertIn("assert_release_lock", text)
        self.assertIn("BUILD_PROJECT_OK", text)


if __name__ == "__main__":
    unittest.main()
