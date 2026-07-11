/**
 * Node Pyodide loader — local node_modules package (OBS-2).
 */

import { type LoadPyodideOptions } from "../runtimePackage";
import { assertArtifactDiscoveryAllowed } from "../artifactDiscovery";
import type { PyodideInterface } from "../types";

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

async function ensureNodeBundleIndexLayout(indexDir: string): Promise<string> {
  const path = await import("node:path");
  const fs = await import("node:fs/promises");
  const resolved = path.resolve(indexDir);
  const npmRoot = path.join(process.cwd(), "node_modules", "pyodide");

  for (const file of ["pyodide.asm.js", "pyodide-lock.json", "python_stdlib.zip"]) {
    const dest = path.join(resolved, file);
    try {
      await fs.access(dest);
    } catch {
      await fs.copyFile(path.join(npmRoot, file), dest);
    }
  }

  const bundledWasm = path.join(resolved, "pyodide.wasm");
  const asmWasm = path.join(resolved, "pyodide.asm.wasm");
  try {
    await fs.access(bundledWasm);
    await fs.copyFile(bundledWasm, asmWasm);
  } catch {
    try {
      await fs.access(asmWasm);
    } catch {
      await fs.copyFile(path.join(npmRoot, "pyodide.asm.wasm"), asmWasm);
    }
  }

  return resolved.endsWith(path.sep) ? resolved : `${resolved}${path.sep}`;
}

/** Acquire a Pyodide interpreter for Node test / CI environments. */
export async function loadPyodideInstance(options?: LoadPyodideOptions): Promise<PyodideInterface> {
  if (options?.runtimePackage) {
    const indexURL = await ensureNodeBundleIndexLayout(options.runtimePackage.indexDir);
    return loadFromIndexURL(indexURL);
  }
  assertArtifactDiscoveryAllowed(options?.allowArtifactDiscovery);
  return loadFromNpmPackageDir(
    (await import("node:path")).join(process.cwd(), "node_modules", "pyodide"),
  );
}
