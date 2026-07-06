/**
 * Pyodide runtime bootstrap — initialize once, cache instance (Phase 5F).
 */

import type { PyodideInterface } from "./types";
import { PYODIDE_INDEX_URL } from "./types";
import { mountCosmologySource } from "./loader";

let pyodidePromise: Promise<PyodideInterface> | null = null;
let cosmologyReady = false;

async function loadPyodideModule(): Promise<{
  loadPyodide: (opts: { indexURL: string }) => Promise<PyodideInterface>;
}> {
  try {
    return (await import("pyodide")) as {
      loadPyodide: (opts: { indexURL: string }) => Promise<PyodideInterface>;
    };
  } catch {
    const path = await import("node:path");
    const { pathToFileURL } = await import("node:url");
    const pkgRoot = path.join(process.cwd(), "node_modules", "pyodide");
    return import(pathToFileURL(path.join(pkgRoot, "pyodide.mjs")).href) as Promise<{
      loadPyodide: (opts: { indexURL: string }) => Promise<PyodideInterface>;
    }>;
  }
}

async function initPyodide(): Promise<PyodideInterface> {
  const { loadPyodide } = await loadPyodideModule();
  const isNode = typeof process !== "undefined" && Boolean(process.versions?.node);
  const pyodide = isNode
    ? await loadPyodide({
        packageDir: (await import("node:path")).join(process.cwd(), "node_modules", "pyodide"),
      } as { indexURL: string })
    : await loadPyodide({ indexURL: PYODIDE_INDEX_URL });
  await mountCosmologySource(pyodide);
  cosmologyReady = true;
  return pyodide;
}

/** Lazily initialize and return the shared Pyodide runtime. */
export async function getPyodideRuntime(): Promise<PyodideInterface> {
  if (!pyodidePromise) {
    pyodidePromise = initPyodide().catch((error) => {
      pyodidePromise = null;
      cosmologyReady = false;
      throw error;
    });
  }
  return pyodidePromise;
}

export function isCosmologyRuntimeReady(): boolean {
  return cosmologyReady;
}

/** Test hook — reset cached runtime between test cases. */
export async function resetPyodideRuntime(): Promise<void> {
  pyodidePromise = null;
  cosmologyReady = false;
}
