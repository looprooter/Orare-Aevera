#!/usr/bin/env python3
"""PUB-2 — Final Windows packaging + Authenticode + Release Candidate + GitHub payload.

Law:
  BUILD_GRAPH produces · Snapshotter records · REL packages · Signing certifies

Never rebuilds science. Never pushes. Never creates tags.
Signing credentials: ORAE_WIN_CERT_PFX + ORAE_WIN_CERT_PASSWORD (+ ORAE_WIN_SIGNTOOL).

Expected Windows outputs under dist/packages/windows/:
  OraeAevara-<ver>-windows-installer.exe  (Authenticode)
  OraeAevara-<ver>-windows-portable.zip   (checksum-only)
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from buildlib.hash_utils import sha256_file  # noqa: E402
from releng.common.identity import AUTHOR, PRODUCT_VERSION, PUBLISHER  # noqa: E402
from releng.common.paths import packages_dir, to_repo_relative  # noqa: E402
from releng.common.release_scope import (  # noqa: E402
    ReleaseScope,
    parse_release_scope,
    release_scope as make_release_scope,
)
from releng.release_candidate import (  # noqa: E402
    ReleaseCandidateError,
    assemble_release_candidate,
    verify_checksums_file,
    verify_release_candidate_binding,
)
from releng.signing import SigningError, sign_package, verify_package  # noqa: E402
from releng.signing.windows import WindowsAuthenticodeProvider  # noqa: E402
from releng.windows.installer import build_windows_installer  # noqa: E402
from releng.windows.portable import build_windows_portable  # noqa: E402


EXPECTED_SCIENCE = {
    "runtime_bundle_sha256": (
        "05af178437f055f2a3c3d74053810f27716946855795325882fef8791bd13064"
    ),
    "calendar_sha256": (
        "0c2a176766235fe2b620d2defff4ff02f4beb7b11597b8f43c56c65f989eac81"
    ),
    "cosmology_sha256": (
        "dfed3a24702fb26e6b9ba3b3f6affd6d4f497e359e6ea759ff63f59e5cc0d61b"
    ),
    "uaec_sha256": (
        "784c6b64f2f720ffd3607208d186d29b4c208ad5dec918d1682fea21c6328b3e"
    ),
}


def _require_signing_env() -> None:
    pfx = os.environ.get("ORAE_WIN_CERT_PFX", "").strip()
    pwd = os.environ.get("ORAE_WIN_CERT_PASSWORD", "").strip()
    tool = os.environ.get("ORAE_WIN_SIGNTOOL", "").strip()
    if not pfx:
        raise SystemExit(
            "ERROR: ORAE_WIN_CERT_PFX unset. "
            "Run: . .\\scripts\\releng\\signing\\arm_windows_signing.ps1"
        )
    if not Path(pfx).is_file():
        raise SystemExit(f"ERROR: PFX not found: {pfx}")
    if not pwd:
        raise SystemExit(
            "ERROR: ORAE_WIN_CERT_PASSWORD unset. Set it in this process only; "
            "do not commit passwords."
        )
    if tool and not Path(tool).is_file():
        raise SystemExit(f"ERROR: ORAE_WIN_SIGNTOOL path missing: {tool}")
    if not WindowsAuthenticodeProvider().is_configured():
        raise SystemExit("ERROR: WindowsAuthenticodeProvider is not configured")


def _stage_extra_package(candidate_dir: Path, src: Path) -> str:
    dest = candidate_dir / "packages" / src.name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dest)
    digest = sha256_file(dest)
    if digest != sha256_file(src):
        raise ReleaseCandidateError(f"Portable stage digest drift: {dest}")
    # Append checksum line if missing.
    sums = candidate_dir / "checksums" / "SHA256SUMS"
    line = f"{digest}  packages/{dest.name}"
    existing = sums.read_text(encoding="utf-8") if sums.is_file() else ""
    if dest.name not in existing:
        with sums.open("a", encoding="utf-8") as fh:
            if existing and not existing.endswith("\n"):
                fh.write("\n")
            fh.write(line + "\n")
    return digest


def _prepare_github_bundle(
    candidate_dir: Path,
    windows_dir: Path,
    *,
    scope: ReleaseScope,
) -> Path:
    out = ROOT / "dist" / "github_release" / candidate_dir.name
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    uploads = out / "uploads"
    uploads.mkdir()
    for name in (
        f"OraeAevara-{PRODUCT_VERSION}-windows-installer.exe",
        f"OraeAevara-{PRODUCT_VERSION}-windows-portable.zip",
    ):
        src = windows_dir / name
        if src.is_file():
            shutil.copy2(src, uploads / name)
    notes = candidate_dir / "release_notes.md"
    if notes.is_file():
        shutil.copy2(notes, out / "RELEASE_NOTES.md")
    sums = candidate_dir / "checksums" / "SHA256SUMS"
    if sums.is_file():
        shutil.copy2(sums, out / "SHA256SUMS")
    # Do not nest full candidate tree — GitHub upload surface is uploads-only.
    manifest = {
        "schema": "orae.github_release_bundle/v1",
        "publisher": PUBLISHER,
        "author": AUTHOR,
        "release_id": candidate_dir.name,
        "product_version": PRODUCT_VERSION,
        "release_scope": scope.to_evidence(),
        "uploads": sorted(p.name for p in uploads.iterdir() if p.is_file()),
        "candidate": to_repo_relative(candidate_dir),
        "publish": False,
        "note": "Local preparation only — do not push/tag/create GitHub Release yet.",
    }
    (out / "bundle_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="PUB-2 Windows finalization (scoped platform release)"
    )
    parser.add_argument("--snapshot-id", required=True)
    parser.add_argument("--release-id", default=f"OraeAevara-{PRODUCT_VERSION}")
    parser.add_argument(
        "--release-scope",
        default="windows-only",
        help="Release scope profile (default: windows-only)",
    )
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Reuse existing packages under dist/packages/windows/",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite Windows packages if present",
    )
    args = parser.parse_args(argv)

    scope_arg = (args.release_scope or "windows-only").strip().lower()
    if scope_arg in {"windows", "windows-only"}:
        scope = make_release_scope("windows-only")
    else:
        try:
            scope = parse_release_scope(scope_arg)
        except ValueError as exc:
            print(f"ERROR: {exc}", file=sys.stderr)
            return 1
        if scope.name != "windows-only":
            print(
                "ERROR: pub2_finalize_windows_release.py only supports "
                "--release-scope windows-only "
                f"(got {scope.name!r})",
                file=sys.stderr,
            )
            return 1

    print(f"publisher={PUBLISHER}")
    print(f"author={AUTHOR}")
    print(f"release_scope={scope.name}")
    print(f"validated_platforms={','.join(scope.validated_platforms)}")
    print(f"excluded_platforms={','.join(scope.excluded_platforms)}")
    _require_signing_env()

    windows_dir = packages_dir("windows")
    windows_dir.mkdir(parents=True, exist_ok=True)

    if not args.skip_build:
        print("BUILD portable ZIP…")
        portable = build_windows_portable(
            args.snapshot_id,
            force=args.force,
            require_certified=True,
            release_scope=scope.name,
        )
        print(f"portable={to_repo_relative(portable.package_path)}")
        print("BUILD installer EXE…")
        installer = build_windows_installer(
            args.snapshot_id,
            force=args.force,
            require_certified=True,
            release_scope=scope.name,
        )
        print(f"installer={to_repo_relative(installer.package_path)}")
    else:
        portable_path = windows_dir / f"OraeAevara-{PRODUCT_VERSION}-windows-portable.zip"
        installer_path = (
            windows_dir / f"OraeAevara-{PRODUCT_VERSION}-windows-installer.exe"
        )
        if not portable_path.is_file() or not installer_path.is_file():
            raise SystemExit("ERROR: --skip-build but Windows packages missing")
        print(f"reuse portable={to_repo_relative(portable_path)}")
        print(f"reuse installer={to_repo_relative(installer_path)}")

    installer_path = windows_dir / f"OraeAevara-{PRODUCT_VERSION}-windows-installer.exe"
    portable_path = windows_dir / f"OraeAevara-{PRODUCT_VERSION}-windows-portable.zip"
    if not installer_path.is_file() or not portable_path.is_file():
        raise SystemExit("ERROR: expected Windows installer + portable missing")

    print("SIGN installer (Authenticode)…")
    try:
        sign_result = sign_package(
            "windows",
            installer_path,
            product_version=PRODUCT_VERSION,
            snapshot_id=args.snapshot_id,
            require_signed=True,
        )
    except SigningError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if not sign_result.signed:
        print("ERROR: installer remained unsigned", file=sys.stderr)
        return 1
    print(f"signed_method={sign_result.method}")

    print("VERIFY Authenticode…")
    try:
        ok = verify_package("windows", installer_path, require_signed=True)
    except SigningError as exc:
        print(f"ERROR: verify failed: {exc}", file=sys.stderr)
        return 1
    if not ok:
        print("ERROR: Authenticode verify returned false", file=sys.stderr)
        return 1
    print("authenticode_verify=OK")

    portable_sha = sha256_file(portable_path)
    installer_sha = sha256_file(installer_path)
    print(f"portable_sha256={portable_sha}")
    print(f"installer_sha256={installer_sha}")

    print("ASSEMBLE Release Candidate (windows-only scope)…")
    try:
        candidate = assemble_release_candidate(
            args.snapshot_id,
            release_id=args.release_id,
            platforms={"windows"},
            require_platforms={"windows"},
            package_overrides={"windows": installer_path},
            sign=False,
            require_signed=False,
            release_scope=scope,
        )
    except (ReleaseCandidateError, SigningError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    # Mark Windows entry as signed + stage portable beside installer.
    cand_dir = candidate.manifest_path.parent
    raw = json.loads(candidate.manifest_path.read_text(encoding="utf-8"))
    win = raw["platforms"]["windows"]
    win["signed"] = True
    win["signature_method"] = sign_result.method
    win["signature_evidence"] = dict(sign_result.evidence)
    win["package_sha256"] = installer_sha
    raw["platforms"]["windows"] = win
    raw["publisher"] = PUBLISHER
    raw["author"] = AUTHOR
    raw["release_scope"] = scope.to_evidence()
    candidate.manifest_path.write_text(
        json.dumps(raw, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )

    portable_digest = _stage_extra_package(cand_dir, portable_path)
    print(f"staged_portable_sha256={portable_digest}")
    verify_checksums_file(cand_dir)
    verify_release_candidate_binding(candidate.manifest_path)

    # Refresh evidence so Authenticode + scope are recorded.
    evidence_path = cand_dir / "evidence" / "evidence_manifest.json"
    if evidence_path.is_file():
        evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
        evidence["release_scope"] = scope.name
        evidence["validated_platforms"] = list(scope.validated_platforms)
        evidence["excluded_platforms"] = list(scope.excluded_platforms)
        evidence["scoped_packages"] = list(scope.packages)
        evidence["publisher"] = PUBLISHER
        evidence["author"] = AUTHOR
        if "windows" in evidence.get("platforms", {}):
            evidence["platforms"]["windows"]["signed"] = True
            evidence["platforms"]["windows"]["signature_method"] = sign_result.method
            evidence["platforms"]["windows"]["signature_evidence"] = dict(
                sign_result.evidence
            )
            evidence["platforms"]["windows"]["package_sha256"] = installer_sha
            evidence["platforms"]["windows"]["chain"] = [
                "package",
                "signature",
                "platform_artifact",
                "snapshot",
                "runtime_bundle",
                "cosmology",
                "calendar",
            ]
        evidence["trust_summary"] = {
            **dict(evidence.get("trust_summary") or {}),
            "windows": "signed",
        }
        evidence_path.write_text(
            json.dumps(evidence, indent=2, sort_keys=False) + "\n", encoding="utf-8"
        )

    # Science digest lock
    science = raw.get("science") or {}
    mismatches = []
    for key, expected in EXPECTED_SCIENCE.items():
        actual = (science.get(key) or "").lower()
        if actual != expected.lower():
            mismatches.append(f"{key}: expected {expected} got {actual or 'missing'}")
    if mismatches:
        print("ERROR: science digests drifted:", file=sys.stderr)
        for m in mismatches:
            print(f"  {m}", file=sys.stderr)
        return 1
    print("science_digests=UNCHANGED")

    # Refresh signatures README for PUB-2
    sig_readme = cand_dir / "signatures" / "README.md"
    sig_readme.write_text(
        (
            "# Signatures (PUB-2)\n\n"
            f"**Publisher:** {PUBLISHER}  \n"
            f"**Author:** {AUTHOR}  \n"
            f"**Release scope:** `{scope.name}`\n\n"
            "## Windows installer\n\n"
            f"- Package: `{installer_path.name}`\n"
            f"- Method: `{sign_result.method}` (Authenticode / signtool)\n"
            "- Embedded PE signature — verify with `signtool verify /pa <exe>`\n\n"
            "## Windows portable ZIP\n\n"
            "- Checksum-only (no Authenticode on ZIP)\n"
            f"- SHA-256: `{portable_sha}`\n\n"
            "## Excluded platforms (not validated for this release)\n\n"
            + "".join(f"- `{p}`\n" for p in scope.excluded_platforms)
            + "\n"
            "## GPG over SHA256SUMS\n\n"
            "Optional `SHA256SUMS.asc` may be added with Rootlooper GPG "
            f"(`Rootlooper-public.asc` in repo root).\n"
        ),
        encoding="utf-8",
    )

    bundle = _prepare_github_bundle(cand_dir, windows_dir, scope=scope)
    print("PUB2_OK")
    print(f"release_id={candidate.release_id}")
    print(f"release_scope={scope.name}")
    print(f"candidate={to_repo_relative(cand_dir)}")
    print(f"github_bundle={to_repo_relative(bundle)}")
    print(f"installer={to_repo_relative(installer_path)}")
    print(f"portable={to_repo_relative(portable_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
