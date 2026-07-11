"""Tests for cosmology Pyodide bundle provenance (Phase R-2B1)."""

from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class PyodideBundleTests(unittest.TestCase):
    def test_build_cosmology_bundle_writes_provenance(self) -> None:
        from buildlib.pyodide_bundle import (
            COSMOLOGY_BUNDLE_FILENAME,
            PROVENANCE_FILENAME,
            PROVENANCE_SCHEMA,
            build_cosmology_bundle,
            read_cosmology_bundle_provenance,
        )
        from buildlib.hash_utils import sha256_file

        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp)
            bundle_path = out_dir / COSMOLOGY_BUNDLE_FILENAME
            build_cosmology_bundle(out_path=bundle_path)

            self.assertTrue(bundle_path.is_file())
            prov_path = out_dir / PROVENANCE_FILENAME
            self.assertTrue(prov_path.is_file())

            record = read_cosmology_bundle_provenance(bundle_dir=out_dir)
            self.assertEqual(record["schema"], PROVENANCE_SCHEMA)
            self.assertEqual(record["bundle_sha256"], sha256_file(bundle_path))
            self.assertGreater(record.get("module_count", 0), 0)

            with zipfile.ZipFile(bundle_path) as zf:
                self.assertIn("pyodide_manifest.json", zf.namelist())
                manifest = json.loads(zf.read("pyodide_manifest.json"))
                self.assertEqual(manifest["schema"], "orae-pyodide-cosmology/v1")
                self.assertGreater(len(manifest["files"]), 0)

    def test_build_project_builds_cosmology_bundle(self) -> None:
        text = (ROOT / "scripts" / "build" / "build_project.py").read_text(encoding="utf-8")
        self.assertIn("build_cosmology_bundle", text)


if __name__ == "__main__":
    unittest.main()
