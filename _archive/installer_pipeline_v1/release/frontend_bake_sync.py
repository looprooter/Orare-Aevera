"""Phase 10.9Q — rebake stale runtime identity strings into compiled entry bundle."""

from __future__ import annotations

import json
import re
from pathlib import Path

from release.frontend_provenance import (
    ENTRY_BUNDLE_FILENAME_RE,
    ProvenanceError,
    fpr_path,
    read_fpr,
    resolve_entry_js_path,
)
from release.hash_utils import sha256_file
from release.runtime_identity import MOBILE_RUNTIME_IDENTITY, RUNTIME_IDENTITY_FILENAME

SHA256_RE = re.compile(r"[a-f0-9]{64}")


def _load_identity_record() -> dict:
    if not MOBILE_RUNTIME_IDENTITY.is_file():
        raise ProvenanceError(f"missing mobile runtime identity: {MOBILE_RUNTIME_IDENTITY}")
    return json.loads(MOBILE_RUNTIME_IDENTITY.read_text(encoding="utf-8"))


def rebake_runtime_identity_in_entry(dist_dir: Path) -> bool:
    """
    Patch compiled entry JS so baked identity strings match FPR + runtime_identity.

    Metro embeds AstroApp/assets/runtime_identity.json at compile time, which may be
    one export behind the final FPR. This pass rewrites stale entry filenames and
  identity hashes inside the entry bundle only.
    """
    if not fpr_path(dist_dir).is_file():
        raise ProvenanceError("rebake requires FPR — call write_fpr first")

    fpr = read_fpr(dist_dir=dist_dir)
    identity = _load_identity_record()
    certified_entry = fpr["entry_bundle"]
    entry_path = resolve_entry_js_path(dist_dir, certified_entry)
    text = entry_path.read_text(encoding="utf-8", errors="replace")
    original = text

    for stale in set(ENTRY_BUNDLE_FILENAME_RE.findall(text)):
        if stale != certified_entry:
            text = text.replace(stale, certified_entry)

    certified_entry_sha = fpr["entry_bundle_sha256"]
    entry_sha_on_disk = sha256_file(entry_path)
    identity_bundle_sha = identity.get("frontend_bundle_sha256")

    for stale in set(ENTRY_BUNDLE_FILENAME_RE.findall(text)):
        if stale != certified_entry:
            text = text.replace(stale, certified_entry)

    if identity_bundle_sha != entry_sha_on_disk:
        if certified_entry_sha not in text:
            for match in SHA256_RE.findall(text):
                if match == certified_entry_sha:
                    continue
                if match == identity.get("frontend_dist_tree_sha256"):
                    continue
                if match == identity.get("engine_wasm_sha256"):
                    continue
                if match == identity.get("aevara_state_sha256"):
                    continue
                if match == identity.get("distribution_lock_sha256"):
                    continue
                if match == identity.get("release_certificate_sha256"):
                    continue
                text = text.replace(match, certified_entry_sha, 1)
                break

    build_id = identity.get("build_id")
    if build_id and isinstance(build_id, str) and len(build_id) == 16:
        for token in set(re.findall(r"[a-f0-9]{16}", text)):
            if token == build_id:
                continue
            if token == fpr["dist_tree_sha256"][:16]:
                continue
            if token in certified_entry:
                continue
            text = text.replace(token, build_id, 1)
            break

    if text != original:
        entry_path.write_text(text, encoding="utf-8")
        return True
    return False


def assert_baked_identity_in_entry(dist_dir: Path) -> None:
    """Compiled entry JS must contain the same certified entry + SHA as FPR/identity."""
    fpr = read_fpr(dist_dir=dist_dir)
    identity = _load_identity_record()
    certified_entry = fpr["entry_bundle"]

    if identity.get("frontend_bundle") != certified_entry:
        raise ProvenanceError(
            "runtime_identity.frontend_bundle != FPR entry_bundle "
            f"({identity.get('frontend_bundle')} != {certified_entry})"
        )
    if identity.get("frontend_bundle_sha256") != fpr.get("entry_bundle_sha256"):
        raise ProvenanceError("runtime_identity.frontend_bundle_sha256 != FPR entry_bundle_sha256")

    entry_path = resolve_entry_js_path(dist_dir, certified_entry)
    text = entry_path.read_text(encoding="utf-8", errors="replace")
    actual_sha = sha256_file(entry_path)

    stale_entries = sorted(
        {name for name in ENTRY_BUNDLE_FILENAME_RE.findall(text) if name != certified_entry}
    )
    if stale_entries:
        raise ProvenanceError(
            f"baked entry bundle contains stale entry filenames: {stale_entries}"
        )

    if certified_entry not in text:
        raise ProvenanceError(
            f"baked entry bundle missing certified entry filename: {certified_entry}"
        )

    if actual_sha != fpr["entry_bundle_sha256"]:
        raise ProvenanceError(
            "entry bundle file SHA256 != FPR entry_bundle_sha256 "
            f"({actual_sha} != {fpr['entry_bundle_sha256']})"
        )

    if identity.get("frontend_bundle_sha256") != fpr["entry_bundle_sha256"]:
        raise ProvenanceError("runtime_identity.frontend_bundle_sha256 != FPR entry_bundle_sha256")


def finalize_entry_identity_bake(dist_dir: Path, *, max_rounds: int = 4) -> None:
    """
    Converge FPR, runtime_identity, and baked entry JS to a single certified entry.

    Must run after write_fpr + write_runtime_identity; rewrites FPR when rebake mutates entry bytes.
    """
    from release.frontend_provenance import write_fpr
    from release.runtime_identity import write_runtime_identity

    for _ in range(max_rounds):
        changed = rebake_runtime_identity_in_entry(dist_dir)
        write_fpr(dist_dir, runtime_mode="release")
        write_runtime_identity(dist_dir=dist_dir)
        try:
            assert_baked_identity_in_entry(dist_dir)
            return
        except ProvenanceError:
            if not changed:
                raise
    raise ProvenanceError(
        f"entry identity rebake did not converge within {max_rounds} rounds"
    )


def certify_frontend_export(dist_dir: Path, *, runtime_mode: str = "release") -> None:
    """
    Finalize certification artifacts after Expo export (Phase 10.9Q).

    Order: FPR → runtime_identity → rebake loop → wasm manifest → final FPR/identity → gate.
    """
    from release.build_provenance_gate import assert_build_provenance_gate
    from release.frontend_bundle_hygiene import finalize_mobile_wasm_manifest_from_fpr
    from release.frontend_provenance import write_fpr
    from release.runtime_identity import write_runtime_identity

    write_fpr(dist_dir, runtime_mode=runtime_mode)
    write_runtime_identity(dist_dir=dist_dir)
    finalize_entry_identity_bake(dist_dir)
    finalize_mobile_wasm_manifest_from_fpr(dist_dir)
    write_runtime_identity(dist_dir=dist_dir)
    write_fpr(dist_dir, runtime_mode=runtime_mode)
    assert_baked_identity_in_entry(dist_dir)
    assert_build_provenance_gate(dist_dir=dist_dir)
