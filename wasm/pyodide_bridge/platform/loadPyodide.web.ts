/**
 * Browser Pyodide loader — script tag + indexURL only (OBS-2, Metro-safe).
 */

import { normalizePyodideIndexURL, type LoadPyodideOptions } from "../runtimePackage";
import { assertArtifactDiscoveryAllowed } from "../artifactDiscovery";
import type { PyodideInterface } from "../types";
import { PYODIDE_INDEX_URL } from "../types";

declare global {
  interface Window {
    loadPyodide?: (config: { indexURL: string }) => Promise<PyodideInterface>;
  }
}

async function loadPyodideFromIndex(indexURL: string): Promise<PyodideInterface> {
  if (typeof window !== "undefined" && window.loadPyodide) {
    return window.loadPyodide({ indexURL });
  }
  if (typeof document === "undefined") {
    throw new Error("Pyodide browser bootstrap requires a DOM environment");
  }
  await new Promise<void>((resolve, reject) => {
    const script = document.createElement("script");
    script.src = `${indexURL}pyodide.js`;
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error(`Failed to load Pyodide from ${script.src}`));
    document.head.appendChild(script);
  });
  if (!window.loadPyodide) {
    throw new Error("Pyodide script loaded but loadPyodide is undefined");
  }
  return window.loadPyodide({ indexURL });
}

/** Acquire a Pyodide interpreter for browser environments. */
export async function loadPyodideInstance(options?: LoadPyodideOptions): Promise<PyodideInterface> {
  if (options?.runtimePackage) {
    return loadPyodideFromIndex(normalizePyodideIndexURL(options.runtimePackage.indexDir));
  }
  assertArtifactDiscoveryAllowed(options?.allowArtifactDiscovery);
  return loadPyodideFromIndex(PYODIDE_INDEX_URL);
}
