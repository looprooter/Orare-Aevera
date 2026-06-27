"""Phase 17G — metadata consumption layer tests."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from COSMOLOGY.metadata import build_field_tooltip, get_all_field_metadata, get_field_metadata
from COSMOLOGY.metadata.field_registry import FIELD_REGISTRY, REQUIRED_HUMAN_SCALE_IDS

V2_EXTENSION_KEYS = frozenset(
    {
        "short_description",
        "interpretation",
        "display_priority",
    }
)


def test_registry_loads_v2_extensions():
    assert len(FIELD_REGISTRY) >= 62
    all_meta = get_all_field_metadata()
    assert len(all_meta) == len(FIELD_REGISTRY)


def test_all_fields_include_metadata_extensions():
    for field_id, entry in FIELD_REGISTRY.items():
        d = entry.to_dict()
        for key in V2_EXTENSION_KEYS:
            assert key in d, f"{field_id} missing {key}"
        assert d["short_description"], f"{field_id} missing short_description"
        assert d["display_priority"] is not None, f"{field_id} missing display_priority"


def test_human_scale_fields_have_interpretation():
    for field_id in REQUIRED_HUMAN_SCALE_IDS:
        meta = get_field_metadata(field_id)
        assert meta is not None
        assert meta["is_human_scale"] is True
        assert meta.get("interpretation"), field_id


def test_tooltip_builder_returns_required_fields():
    tooltip = build_field_tooltip("distance_km")
    assert tooltip is not None
    assert tooltip["field_id"] == "distance_km"
    assert tooltip["description"]
    assert tooltip["interpretation"]
    assert tooltip["related_fields"] == [
        "distance_au",
        "distance_million_km",
        "distance_rate_km_per_day",
    ]
    assert len(tooltip["examples"]) >= 1


def test_tooltip_builder_velocity_and_angular_rate():
    vel = build_field_tooltip("velocity_km_per_s")
    assert vel is not None
    assert "velocity_km_per_day" in vel["related_fields"]
    assert vel["interpretation"]

    ang = build_field_tooltip("longitude_rate_arcsec_per_hour")
    assert ang is not None
    assert "longitude_rate_deg_per_day" in ang["related_fields"]


def test_unknown_field_returns_none():
    assert get_field_metadata("not_registered_field_xyz") is None
    assert build_field_tooltip("not_registered_field_xyz") is None


def test_react_safe_serialization():
    payload = get_all_field_metadata()
    encoded = json.dumps(payload)
    decoded = json.loads(encoded)
    assert len(decoded) == len(FIELD_REGISTRY)
    # Ensure no circular structure — round-trip succeeds
    for field_id, meta in decoded.items():
        assert meta["id"] == field_id
        assert isinstance(meta.get("visible_in"), list)


def test_no_missing_human_scale_field_ids():
    missing = REQUIRED_HUMAN_SCALE_IDS - set(FIELD_REGISTRY.keys())
    assert not missing


def test_metadata_package_still_pure():
    root = Path(__file__).resolve().parents[1] / "COSMOLOGY" / "metadata"
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                mod = node.module
                assert not mod.startswith("COSMOLOGY.core"), mod
                assert not mod.startswith("COSMOLOGY.ephemeris"), mod
                assert not mod.startswith("COSMOLOGY.output.derived"), mod
                assert not mod.startswith("COSMOLOGY.output.direct"), mod


def test_display_priority_grouping():
    assert get_field_metadata("distance_km")["display_priority"] == 101
    assert 100 <= get_field_metadata("distance_au")["display_priority"] < 200
    assert 200 <= get_field_metadata("velocity_km_per_s")["display_priority"] < 300
    assert 300 <= get_field_metadata("longitude_rate_arcsec_per_hour")["display_priority"] < 400
    assert 500 <= get_field_metadata("illumination_percent")["display_priority"] < 600
    assert get_field_metadata("unit_family")["display_priority"] >= 750
