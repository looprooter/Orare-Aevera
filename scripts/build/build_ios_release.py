#!/usr/bin/env python3
"""BUILD_GRAPH.platform.ios — Phase C scaffolding.

Registers certified iOS application_package metadata for already-built
.app / IPA inputs. Does not compile, sign, or publish.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from buildlib.platform_mobile import (  # noqa: E402
    MobilePlatformArtifactError,
    register_ios_application_package,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Register iOS platform artifact metadata (Phase C scaffolding). "
            "Does not build IPAs or call Release Engineering."
        )
    )
    parser.add_argument(
        "--app",
        type=Path,
        help="Existing .app bundle directory to register",
    )
    parser.add_argument("--ipa", type=Path, help="Existing IPA to register")
    parser.add_argument(
        "--architecture",
        default="arm64",
        help="Architecture label (default: arm64)",
    )
    args = parser.parse_args(argv)

    if args.app is None and args.ipa is None:
        parser.error(
            "Phase C scaffolding requires --app and/or --ipa. "
            "Native iOS compilation is out of scope for this phase."
        )

    try:
        record = register_ios_application_package(
            app_bundle=args.app,
            ipa=args.ipa,
            architecture=args.architecture,
        )
    except MobilePlatformArtifactError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print("IOS_PLATFORM_ARTIFACT_OK")
    print(f"role={record.role}")
    print(f"path={record.path}")
    print(f"manifest_sha256={record.manifest_sha256}")
    print(
        "NOTE: Phase C scaffolding only — no App Store upload, no signing ceremony"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
