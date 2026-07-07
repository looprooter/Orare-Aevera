/**
 * Browser-only COSMOLOGY mount for Metro web/static export (Phase 5M-0).
 * Canonical implementation: wasm/pyodide_bridge/loader.ts (Node repo + zip + browser).
 */

import { unzipSync } from "fflate";
import type { PyodideInterface } from "../../../pyodide_bridge/types";

const VFS_ROOT = "/cosmology_repo";

const INCLUDE_PREFIXES = [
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

const EXCLUDE_DIR_NAMES = new Set([
  "observatory",
  "accuracy",
  "stability",
  "validation",
  "api",
  "engine",
]);

function isAllowed(relPosix: string): boolean {
  if (!relPosix.startsWith("COSMOLOGY/")) {
    return false;
  }
  const parts = relPosix.split("/");
  if (parts.some((part) => EXCLUDE_DIR_NAMES.has(part))) {
    return false;
  }
  return INCLUDE_PREFIXES.some((prefix) => relPosix.startsWith(prefix));
}

async function mountFromZipUrl(pyodide: PyodideInterface, zipUrl: string): Promise<void> {
  const response = await fetch(zipUrl);
  if (!response.ok) {
    throw new Error(`Failed to fetch COSMOLOGY Pyodide bundle: ${zipUrl} (${response.status})`);
  }
  const bytes = new Uint8Array(await response.arrayBuffer());
  mountFromZipBytes(pyodide, bytes);
}

function mountFromZipBytes(pyodide: PyodideInterface, bytes: Uint8Array): void {
  const entries = unzipSync(bytes);
  for (const [name, content] of Object.entries(entries)) {
    if (!name.endsWith(".py") || !isAllowed(name)) {
      continue;
    }
    const vfsPath = `${VFS_ROOT}/${name}`;
    const parent = vfsPath.slice(0, vfsPath.lastIndexOf("/"));
    pyodide.FS.mkdirTree(parent);
    pyodide.FS.writeFile(vfsPath, content);
  }
}

export type MountOptions = {
  zipUrl?: string;
  zipBytes?: Uint8Array;
};

export async function mountCosmologySource(
  pyodide: PyodideInterface,
  options: MountOptions = {},
): Promise<void> {
  if (options.zipBytes) {
    mountFromZipBytes(pyodide, options.zipBytes);
  } else if (options.zipUrl) {
    await mountFromZipUrl(pyodide, options.zipUrl);
  } else {
    const bundleUrl =
      process.env.EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL ??
      "/artifacts/pyodide/cosmology_bundle.zip";
    await mountFromZipUrl(pyodide, bundleUrl);
  }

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

export { VFS_ROOT };
