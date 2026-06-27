"""Phase 17F — canonical field metadata registry tests."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from COSMOLOGY.core.engine import CosmicEngine
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.metadata import (
    get_all_field_metadata,
    get_field_metadata,
    get_fields_by_category,
    get_fields_by_family,
    get_fields_by_platform,
    has_metadata,
)
from COSMOLOGY.metadata.field_registry import (
    FIELD_REGISTRY,
    REQUIRED_HUMAN_SCALE_IDS,
    REQUIRED_VISIBILITY_FIELD_IDS,
)
from COSMOLOGY.metadata.field_types import FieldMetadata
from COSMOLOGY.output.pipeline import build_live_output
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000

REQUIRED_KEYS = frozenset(
    {
        "id",
        "label",
        "description",
        "unit",
        "canonical_source",
        "family",
        "category",
        "layer",
        "is_human_scale",
        "is_canonical",
        "visible_in",
        "short_description",
        "interpretation",
        "display_priority",
    }
)


@pytest.fixture
def engine() -> CosmicEngine:
    return CosmicEngine(VSOP87Backend())


@pytest.fixture
def t_sample() -> float:
    return tt_seconds_since_j2000(0.0) + 86400.0 * 365.25 * 12.0


def test_registry_loads():
    assert len(FIELD_REGISTRY) >= 50
    assert len(get_all_field_metadata()) == len(FIELD_REGISTRY)


def test_field_lookup_works():
    meta = get_field_metadata("distance_km")
    assert meta is not None
    assert meta["id"] == "distance_km"
    assert meta["label"] == "distance_km"
    assert meta["unit"] == "km"
    assert meta["canonical_source"] == "distance_au"
    assert meta["is_human_scale"] is True
    assert meta["is_canonical"] is False


def test_unknown_field_returns_none():
    assert get_field_metadata("not_a_real_field_xyz") is None
    assert has_metadata("not_a_real_field_xyz") is False
    assert has_metadata("distance_km") is True


def test_metadata_schema_valid():
    for field_id, entry in FIELD_REGISTRY.items():
        d = entry.to_dict()
        assert REQUIRED_KEYS <= set(d.keys()), field_id
        assert d["id"] == field_id
        assert d["label"] == field_id
        assert d["layer"] in ("direct", "derived", "view_model")
        assert isinstance(d["visible_in"], list)
        assert len(d["visible_in"]) >= 1


def test_human_scale_fields_registered():
    missing = REQUIRED_HUMAN_SCALE_IDS - set(FIELD_REGISTRY.keys())
    assert not missing, f"missing human-scale registry entries: {missing}"
    for field_id in REQUIRED_HUMAN_SCALE_IDS:
        meta = get_field_metadata(field_id)
        assert meta is not None
        assert meta["is_human_scale"] is True

    for field_id in REQUIRED_VISIBILITY_FIELD_IDS:
        assert has_metadata(field_id), field_id


def test_filter_helpers():
    distance = get_fields_by_family("distance")
    assert "distance_km" in distance
    assert "distance_au" in distance

    lunar = get_fields_by_category("lunar")
    assert "illumination_percent" in lunar

    dev = get_fields_by_platform("developer")
    assert "distance_km" in dev
    assert len(dev) == len(FIELD_REGISTRY)


def test_metadata_package_purity():
    root = Path(__file__).resolve().parents[1] / "COSMOLOGY" / "metadata"
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                mod = node.module
                assert not mod.startswith("COSMOLOGY.core"), mod
                assert not mod.startswith("COSMOLOGY.ephemeris"), mod
                assert not mod.startswith("COSMOLOGY.astronomy"), mod
                assert not mod.startswith("COSMOLOGY.output.derived"), mod
                assert not mod.startswith("COSMOLOGY.output.direct"), mod


def test_longitude_rate_metadata_example():
    meta = get_field_metadata("longitude_rate_arcsec_per_hour")
    assert meta is not None
    assert meta["family"] == "angular_rate"
    assert meta["canonical_source"] == "longitude_rate_deg_per_day"
    assert "astronomy" in meta["visible_in"]
    assert "astrology" in meta["visible_in"]


def test_developer_observatory_human_scale_paths_remain(engine: CosmicEngine, t_sample: float):
    dev = build_live_output(engine, t_sample).view_model.observatory["developer"]
    moon_geo = dev["geocentric_states"]["moon"]
    for key in (
        "distance_km",
        "distance_million_km",
        "velocity_km_per_s",
    ):
        assert key in moon_geo, key

    rates = moon_geo["rates"]
    assert "longitude_rate_arcsec_per_hour" in rates
    assert "distance_rate_km_per_day" in rates

    helio_moon = dev["heliocentric_states"]["moon"]
    assert "distance_km" in helio_moon
    assert helio_moon["position_au"]["x_km"] is not None

    motion_mars = dev["planetary_motion"]["mars"]
    assert "heliocentric_longitude_rate_arcsec_per_hour" in motion_mars

    orbital_earth = dev["orbital_metrics"]["earth"]
    assert "longitude_rate_arcsec_per_hour" in orbital_earth


def test_field_metadata_is_frozen_dataclass():
    entry = FIELD_REGISTRY["distance_au"]
    assert isinstance(entry, FieldMetadata)
    with pytest.raises(Exception):
        entry.label = "changed"  # type: ignore[misc]
