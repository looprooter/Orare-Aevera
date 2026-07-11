/**
 * Node Pyodide loader — local node_modules package (OBS-2 / OBS-3G2 Phase 5).
 *
 * Certified Runtime Bundle roots must already contain the official indexURL layout.
 * No repair / copy / alias synthesis at load time.
 */

import { type LoadPyodideOptions, normalizePyodideIndexURL } from "../runtimePackage";
import { assertArtifactDiscoveryAllowed } from "../artifactDiscovery";
import type { PyodideInterface } from "../types";

const INDEX_REQUIRED = [
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json",
] as const;

const FORBIDDEN = ["pyodide.wasm", "stdlib", "wheels"] as const;

async function loadFromNpmPackageDir(packageDir: string): Promise<PyodideInterface> {
  const path = await import("node:path");
  const { pathToFileURL } = await import("node:url");
  const pkgRoot = path.resolve(packageDir);
  const { loadPyodide } = (await import(pathToFileURL(path.join(pkgRoot, "pyodide.mjs")).href)) as {
    loadPyodide: (opts: { indexURL?: string; packageDir?: string }) => Promise<PyodideInterface>;
  };
  return loadPyodide({ packageDir: pkgRoot });
}

async function loadFromIndexURL(indexURL: string): Promise<PyodideInterface> {
  const path = await import("node:path");
  const { pathToFileURL } = await import("node:url");
  const pkgRoot = path.join(process.cwd(), "node_modules", "pyodide");
  const { loadPyodide } = (await import(pathToFileURL(path.join(pkgRoot, "pyodide.mjs")).href)) as {
    loadPyodide: (opts: { indexURL: string }) => Promise<PyodideInterface>;
  };
  return loadPyodide({ indexURL });
}

/** Assert staged Runtime Bundle pyodide/ matches the official index — no self-repair. */
async function assertCanonicalNodeBundleIndex(indexDir: string): Promise<string> {
  const path = await import("node:path");
  const fs = await import("node:fs/promises");
  const resolved = path.resolve(indexDir);

  for (const file of INDEX_REQUIRED) {
    try {
      await fs.access(path.join(resolved, file));
    } catch {
      throw new Error(
        `Runtime Bundle Pyodide index incomplete at ${resolved}: missing ${file} ` +
          `(OBS-3G2 Phase 5 — no Node repair helpers)`,
      );
    }
  }

  for (const name of FORBIDDEN) {
    try {
      await fs.access(path.join(resolved, name));
      throw new Error(
        `Runtime Bundle contains retired compatibility artifact: ${name} under ${resolved}`,
      );
    } catch (error) {
      if (error instanceof Error && error.message.includes("retired compatibility")) {
        throw error;
      }
      // access failed → absent → good
    }
  }

  return normalizePyodideIndexURL(resolved);
}

/** Acquire a Pyodide interpreter for Node test / CI environments. */
export async function loadPyodideInstance(options?: LoadPyodideOptions): Promise<PyodideInterface> {
  if (options?.runtimePackage) {
    const indexURL = await assertCanonicalNodeBundleIndex(options.runtimePackage.indexDir);
    return loadFromIndexURL(indexURL);
  }
  assertArtifactDiscoveryAllowed(options?.allowArtifactDiscovery);
  return loadFromNpmPackageDir(
    (await import("node:path")).join(process.cwd(), "node_modules", "pyodide"),
  );
}
