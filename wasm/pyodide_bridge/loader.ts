/**
 * Mount curated COSMOLOGY source into Pyodide virtual FS (Phase 5F).
 *
 * Excludes observatory/, accuracy/, and other audit-only packages.
 */

import type { PyodideInterface } from "./types";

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

async function mountFromNodeRepo(pyodide: PyodideInterface, repoRoot: string): Promise<void> {
  const fs = await import("node:fs/promises");
  const path = await import("node:path");

  async function walk(dir: string): Promise<void> {
    const entries = await fs.readdir(dir, { withFileTypes: true });
    for (const entry of entries) {
      const localPath = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        if (EXCLUDE_DIR_NAMES.has(entry.name)) {
          continue;
        }
        await walk(localPath);
        continue;
      }
      if (!entry.name.endsWith(".py")) {
        continue;
      }
      const rel = path.relative(repoRoot, localPath).split(path.sep).join("/");
      if (!isAllowed(rel)) {
        continue;
      }
      const vfsPath = `${VFS_ROOT}/${rel}`;
      const parent = vfsPath.slice(0, vfsPath.lastIndexOf("/"));
      pyodide.FS.mkdirTree(parent);
      const content = await fs.readFile(localPath);
      pyodide.FS.writeFile(vfsPath, new Uint8Array(content));
    }
  }

  await walk(path.join(repoRoot, "COSMOLOGY"));
}

async function mountFromZipUrl(pyodide: PyodideInterface, zipUrl: string): Promise<void> {
  const response = await fetch(zipUrl);
  if (!response.ok) {
    throw new Error(`Failed to fetch COSMOLOGY Pyodide bundle: ${zipUrl} (${response.status})`);
  }
  const bytes = new Uint8Array(await response.arrayBuffer());
  await mountFromZipBytes(pyodide, bytes);
}

async function mountFromZipBytes(pyodide: PyodideInterface, bytes: Uint8Array): Promise<void> {
  let unzipSync: (data: Uint8Array) => Record<string, Uint8Array>;
  try {
    ({ unzipSync } = await import("fflate"));
  } catch {
    const path = await import("node:path");
    const { pathToFileURL } = await import("node:url");
    const pkgRoot = path.join(process.cwd(), "node_modules", "fflate");
    ({ unzipSync } = (await import(pathToFileURL(path.join(pkgRoot, "esm", "browser.js")).href)) as {
      unzipSync: (data: Uint8Array) => Record<string, Uint8Array>;
    });
  }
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

function resolveRepoRoot(): string | null {
  if (typeof process === "undefined" || !process.versions?.node) {
    return null;
  }
  if (process.env.PYODIDE_COSMOLOGY_REPO_ROOT) {
    return process.env.PYODIDE_COSMOLOGY_REPO_ROOT;
  }
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("node:path") as typeof import("node:path");
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { fileURLToPath } = require("node:url") as typeof import("node:url");
    return path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
  } catch {
    return null;
  }
}

export type MountOptions = {
  repoRoot?: string;
  zipUrl?: string;
  zipBytes?: Uint8Array;
};

/** Stage allowed COSMOLOGY modules and wire sys.path for CosmologyAPI imports. */
export async function mountCosmologySource(
  pyodide: PyodideInterface,
  options: MountOptions = {},
): Promise<void> {
  if (options.zipBytes) {
    await mountFromZipBytes(pyodide, options.zipBytes);
  } else if (options.zipUrl) {
    await mountFromZipUrl(pyodide, options.zipUrl);
  } else {
    const repoRoot = options.repoRoot ?? resolveRepoRoot();
    if (!repoRoot) {
      const bundleUrl =
        process.env.EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL ??
        "/artifacts/pyodide/cosmology_bundle.zip";
      await mountFromZipUrl(pyodide, bundleUrl);
    } else {
      await mountFromNodeRepo(pyodide, repoRoot);
    }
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
