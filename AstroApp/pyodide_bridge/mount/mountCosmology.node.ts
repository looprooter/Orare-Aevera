/**
 * Node COSMOLOGY mount — repo walk or zip with Node filesystem (OBS-2).
 */

import type { PyodideInterface } from "../types";
import { isResolvedFilesystemPath } from "../runtimePackage";
import { assertArtifactDiscoveryAllowed } from "../artifactDiscovery";
import { isAllowed, type MountOptions, VFS_ROOT, wireCosmologyBridge } from "./shared";

async function mountFromNodeRepo(pyodide: PyodideInterface, repoRoot: string): Promise<void> {
  const fs = await import("node:fs/promises");
  const path = await import("node:path");

  async function walk(dir: string): Promise<void> {
    const entries = await fs.readdir(dir, { withFileTypes: true });
    for (const entry of entries) {
      const localPath = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        if (entry.name === "observatory" || entry.name === "accuracy" || entry.name === "stability" ||
            entry.name === "validation" || entry.name === "api" || entry.name === "engine") {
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
  if (process.env.PYODIDE_COSMOLOGY_REPO_ROOT) {
    return process.env.PYODIDE_COSMOLOGY_REPO_ROOT;
  }
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("node:path") as typeof import("node:path");
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { fileURLToPath } = require("node:url") as typeof import("node:url");
    return path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");
  } catch {
    return null;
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
      await mountFromZipBytes(pyodide, bytes);
    } else {
      await mountFromZipUrl(pyodide, options.runtimePackage.cosmologyBundle);
    }
  } else if (options.zipBytes) {
    await mountFromZipBytes(pyodide, options.zipBytes);
  } else if (options.zipUrl) {
    await mountFromZipUrl(pyodide, options.zipUrl);
  } else {
    assertArtifactDiscoveryAllowed(options.allowArtifactDiscovery);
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

  await wireCosmologyBridge(pyodide);
}

export { VFS_ROOT };
