/** Shared COSMOLOGY VFS mount rules and Python bridge wiring (OBS-2). */

export const VFS_ROOT = "/cosmology_repo";

export const INCLUDE_PREFIXES = [
  "COSMOLOGY/public/",
  "COSMOLOGY/core/",
  "COSMOLOGY/ephemeris/",
  "COSMOLOGY/astronomy/",
  "COSMOLOGY/orientation/",
  "COSMOLOGY/time/",
  "COSMOLOGY/utils/",
  "COSMOLOGY/output/",
  "COSMOLOGY/metadata/",
  "COSMOLOGY/reference/",
  "COSMOLOGY/bodies/",
  "COSMOLOGY/diagnostics/",
  "COSMOLOGY/models/",
  "COSMOLOGY/__init__.py",
];

export const EXCLUDE_DIR_NAMES = new Set([
  "observatory",
  "accuracy",
  "stability",
  "validation",
  "api",
  "engine",
]);

export function isAllowed(relPosix: string): boolean {
  if (!relPosix.startsWith("COSMOLOGY/")) {
    return false;
  }
  const parts = relPosix.split("/");
  if (parts.some((part) => EXCLUDE_DIR_NAMES.has(part))) {
    return false;
  }
  return INCLUDE_PREFIXES.some((prefix) => relPosix.startsWith(prefix));
}

export type MountOptions = {
  repoRoot?: string;
  zipUrl?: string;
  zipBytes?: Uint8Array;
  /** OBS-3DC2 — injected runtime package (bundle path); skips discovery when set. */
  runtimePackage?: import("../runtimePackage").PyodideRuntimePackage;
  /** OBS-3DD — false in certified runtime. */
  allowArtifactDiscovery?: boolean;
};

/** Stage sys.path and CosmologyAPI bridge callables after VFS population. */
export async function wireCosmologyBridge(pyodide: {
  runPythonAsync: (code: string) => Promise<unknown>;
}): Promise<void> {
  await pyodide.runPythonAsync(`
import sys
if "${VFS_ROOT}" not in sys.path:
    sys.path.insert(0, "${VFS_ROOT}")
from COSMOLOGY.public.api import CosmologyAPI
import json

_api = CosmologyAPI()

def _resolve_t(t):
    if t is None:
        from datetime import datetime, timezone
        from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
        return float(mayan_seconds_since_epoch(datetime.now(timezone.utc)))
    return float(t)

def cosmology_compute(t):
    return _api.compute(_resolve_t(t))

def cosmology_live(t, include_direct=False, include_derived=False):
    return _api.live(
        _resolve_t(t),
        include_direct=bool(include_direct),
        include_derived=bool(include_derived),
    )

def cosmology_field_metadata():
    return _api.field_metadata()
`);
}
