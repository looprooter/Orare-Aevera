/** Minimal Pyodide surface used by the COSMOLOGY bridge (Phase 5F). */

export type PyodideInterface = {
  runPythonAsync: (code: string) => Promise<unknown>;
  FS: {
    mkdirTree: (path: string) => void;
    writeFile: (path: string, data: string | Uint8Array) => void;
  };
  globals: {
    get: (name: string) => unknown;
    set: (name: string, value: unknown) => void;
  };
};

export type CosmicState = Record<string, unknown>;

export const PYODIDE_INDEX_URL =
  process.env.EXPO_PUBLIC_PYODIDE_INDEX_URL ??
  "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/";

export const ENGINE_CONTRACT_VERSION = "v1";
export const ENGINE_IMPLEMENTATION_VERSION = "3.0.0";
export const EPOCH_ID = "ORAE_AEVARA";
