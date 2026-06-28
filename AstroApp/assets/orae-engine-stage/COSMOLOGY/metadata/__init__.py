"""COSMOLOGY field metadata registry — presentation layer only."""

from COSMOLOGY.metadata.consumption import build_field_tooltip
from COSMOLOGY.metadata.field_registry import (
    get_all_field_metadata,
    get_field_metadata,
    get_fields_by_category,
    get_fields_by_family,
    get_fields_by_platform,
    has_metadata,
)
from COSMOLOGY.metadata.field_types import FieldMetadata

__all__ = [
    "FieldMetadata",
    "build_field_tooltip",
    "get_all_field_metadata",
    "get_field_metadata",
    "get_fields_by_category",
    "get_fields_by_family",
    "get_fields_by_platform",
    "has_metadata",
]
