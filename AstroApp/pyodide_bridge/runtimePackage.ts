/**
 * OBS-3DC2 — Resolved Pyodide runtime package (distribution handles, not discovery).
 *
 * Conceptually one immutable runtime package: interpreter + stdlib + wheels + cosmology zip.
 */

/** Snake_case bundle handles — mirrors ResolvedRuntimeBundle.engines.cosmology. */
export type PyodideRuntimePackageHandles = {
  pyodide_index_dir: string;
  pyodide_js: string;
  pyodide_wasm: string;
  stdlib_dir: string;
  wheels_dir: string;
  cosmology_bundle: string;
};

/** Coherent Pyodide runtime package consumed by platform loaders. */
export type PyodideRuntimePackage = {
  indexDir: string;
  js: string;
  wasm: string;
  stdlibDir: string;
  wheelsDir: string;
  cosmologyBundle: string;
};

export type LoadPyodideOptions = {
  runtimePackage?: PyodideRuntimePackage;
  /** OBS-3DD — false in certified runtime; discovery loaders throw when unset without package. */
  allowArtifactDiscovery?: boolean;
};

export function buildPyodideRuntimePackage(handles: PyodideRuntimePackageHandles): PyodideRuntimePackage {
  return {
    indexDir: handles.pyodide_index_dir,
    js: handles.pyodide_js,
    wasm: handles.pyodide_wasm,
    stdlibDir: handles.stdlib_dir,
    wheelsDir: handles.wheels_dir,
    cosmologyBundle: handles.cosmology_bundle,
  };
}

export function isResolvedFilesystemPath(location: string): boolean {
  if (/^https?:\/\//i.test(location)) {
    return false;
  }
  if (location.startsWith("/assets/") || location.startsWith("@/")) {
    return false;
  }
  if (typeof process === "undefined" || !process.versions?.node) {
    return false;
  }
  return true;
}

/** Normalize bundle index directory to Pyodide indexURL (trailing slash or file:///). */
export function normalizePyodideIndexURL(indexDir: string): string {
  if (/^https?:\/\//i.test(indexDir)) {
    return indexDir.endsWith("/") ? indexDir : `${indexDir}/`;
  }
  if (isResolvedFilesystemPath(indexDir)) {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("node:path") as typeof import("node:path");
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { pathToFileURL } = require("node:url") as typeof import("node:url");
    const resolved = path.resolve(indexDir);
    const withSep = resolved.endsWith(path.sep) ? resolved : `${resolved}${path.sep}`;
    return pathToFileURL(withSep).href;
  }
  return indexDir.endsWith("/") ? indexDir : `${indexDir}/`;
}
