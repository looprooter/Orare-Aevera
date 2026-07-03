"""Compatibility shim — package renamed to buildlib (CLEAN-17)."""

from buildlib.hash_utils import sha256_bytes, sha256_file, sha256_tree

__all__ = ["sha256_bytes", "sha256_file", "sha256_tree"]
