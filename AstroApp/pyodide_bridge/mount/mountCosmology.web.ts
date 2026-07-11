/**
 * Browser COSMOLOGY mount — zip fetch + fflate only (OBS-2, Metro-safe).
 */

import { unzipSync } from "fflate";

import type { PyodideInterface } from "../types";
import { isResolvedFilesystemPath } from "../runtimePackage";
import { assertArtifactDiscoveryAllowed } from "../artifactDiscovery";
import { isAllowed, type MountOptions, VFS_ROOT, wireCosmologyBridge } from "./shared";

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

/** Stage allowed COSMOLOGY modules and wire sys.path for CosmologyAPI imports. */
export async function mountCosmologySource(
  pyodide: PyodideInterface,
  options: MountOptions = {},
): Promise<void> {
  if (options.runtimePackage) {
    if (isResolvedFilesystemPath(options.runtimePackage.cosmologyBundle)) {
      const fs = await import("node:fs/promises");
      const bytes = new Uint8Array(await fs.readFile(options.runtimePackage.cosmologyBundle));
      mountFromZipBytes(pyodide, bytes);
    } else {
      await mountFromZipUrl(pyodide, options.runtimePackage.cosmologyBundle);
    }
  } else if (options.zipBytes) {
    mountFromZipBytes(pyodide, options.zipBytes);
  } else if (options.zipUrl) {
    await mountFromZipUrl(pyodide, options.zipUrl);
  } else {
    assertArtifactDiscoveryAllowed(options.allowArtifactDiscovery);
    const bundleUrl =
      process.env.EXPO_PUBLIC_PYODIDE_COSMOLOGY_BUNDLE_URL ??
      "/artifacts/pyodide/cosmology_bundle.zip";
    await mountFromZipUrl(pyodide, bundleUrl);
  }

  await wireCosmologyBridge(pyodide);
}

export { VFS_ROOT };
