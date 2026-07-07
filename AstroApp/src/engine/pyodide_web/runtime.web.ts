/**
 * Browser-only Pyodide bootstrap for Metro web/static export (Phase 5M-0).
 * Canonical implementation: wasm/pyodide_bridge/runtime.ts (Node + browser).
 */

import type { PyodideInterface } from "../../../pyodide_bridge/types";
import { PYODIDE_INDEX_URL } from "../../../pyodide_bridge/types";
import { mountCosmologySource } from "./loader.web";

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

let pyodidePromise: Promise<PyodideInterface> | null = null;
let cosmologyReady = false;

async function initPyodide(): Promise<PyodideInterface> {
  const pyodide = await loadPyodideFromIndex(PYODIDE_INDEX_URL);
  await mountCosmologySource(pyodide);
  cosmologyReady = true;
  return pyodide;
}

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

export async function resetPyodideRuntime(): Promise<void> {
  pyodidePromise = null;
  cosmologyReady = false;
}
