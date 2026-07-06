/**
 * Host reference-engine query — DEV / CI ONLY (Phase 5F).
 *
 * Production cosmology runs via Pyodide (`wasm/pyodide_bridge`). This module remains
 * for legacy parity tests that explicitly inject a host override.
 */

declare global {
  interface Window {
    __ORAE_HOST_ENGINE_QUERY__?: (input: string) => string | null | undefined;
  }
}

export type HostEngineQueryFn = (input: string) => string | null;

let hostQueryOverride: HostEngineQueryFn | null = null;

/** Test hook — inject host engine without subprocess. */
export function setHostEngineQueryOverride(fn: HostEngineQueryFn | null): void {
  hostQueryOverride = fn;
}

function resolveNodeHostQuery(): HostEngineQueryFn | null {
  if (typeof process === "undefined" || !process.versions?.node) {
    return null;
  }
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { spawnSync } = require("node:child_process") as typeof import("node:child_process");
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("node:path") as typeof import("node:path");
    const repoRoot = path.resolve(__dirname, "../../..");
    const python = process.env.PYTHON ?? "python";
    return (input: string) => {
      const result = spawnSync(python, ["-m", "engine.query"], {
        cwd: repoRoot,
        input,
        encoding: "utf8",
        env: {
          ...process.env,
          // Embedded Python reference engine — must not recurse into WASM (Phase 10.9D).
          ORAE_PRODUCT_RUNTIME: "dev",
          ORACLE_CALENDAR_MODE: "artifact",
        },
      });
      if (result.status !== 0 || !result.stdout) {
        return null;
      }
      return result.stdout;
    };
  } catch {
    return null;
  }
}

export function resolveHostEngineQuery(): HostEngineQueryFn | null {
  if (hostQueryOverride) {
    return hostQueryOverride;
  }
  if (typeof window !== "undefined" && typeof window.__ORAE_HOST_ENGINE_QUERY__ === "function") {
    return (input: string) => window.__ORAE_HOST_ENGINE_QUERY__!(input) ?? null;
  }
  return resolveNodeHostQuery();
}
