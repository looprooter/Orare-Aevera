/**
 * R-2 — Expo/React Native Pyodide loader.
 *
 * Does not execute Python in Hermes. Materializes Certified assets, waits for
 * the embedded WebView host, initializes Pyodide+COSMOLOGY inside Chromium,
 * then returns a thin proxy for the cosmology substrate.
 */

import type { LoadPyodideOptions } from "../runtimePackage";
import type { PyodideInterface } from "../types";

export const NATIVE_PYODIDE_HOST_REQUIRED =
  "Pyodide native host required: use embedded WebView (R-2), not Hermes.";

function createHostProxy(): PyodideInterface {
  const pendingGlobals: Record<string, unknown> = {};

  return {
    async runPythonAsync(code: string): Promise<unknown> {
      const { HostBridge } = await import("@/runtime/HostBridge");
      const globalsSnapshot = { ...pendingGlobals };
      const response = await HostBridge.request("run_python", {
        code,
        globals: globalsSnapshot,
      });
      if (!response.success) {
        throw new Error(response.error ?? "run_python failed");
      }
      return response.result;
    },
    FS: {
      mkdirTree: () => undefined,
      writeFile: () => undefined,
    },
    globals: {
      get: (name: string) => pendingGlobals[name],
      set: (name: string, value: unknown) => {
        pendingGlobals[name] = value;
      },
    },
  };
}

/** Acquire Pyodide via embedded WebView host (canonical mobile path). */
export async function loadPyodideInstance(options?: LoadPyodideOptions): Promise<PyodideInterface> {
  const { HostBridge } = await import("@/runtime/HostBridge");
  const { materializePyodideHostAssets } = await import(
    "@/runtime/materializePyodideHostAssets"
  );
  const { STAGE, stageBegin, stageFail, stagePass } = await import("@/runtime/stageLog");

  stageBegin(STAGE.LOAD_PYODIDE);
  try {
    const paths = await materializePyodideHostAssets();
    console.log("[Orae] Native Pyodide launcher → WebView host", paths.indexURL);

    await HostBridge.waitForBridgeDom();
    await HostBridge.init({
      indexURL: paths.indexURL,
      cosmologyBundleURL: paths.cosmologyBundleURL,
      bundleId: options?.runtimePackage ? "certified" : undefined,
    });

    const ok = await HostBridge.ping();
    if (!ok) {
      throw new Error("host.ping failed after init");
    }

    // R-2.5: exercise cosmology once so FAIL cannot hide behind UI-ready.
    try {
      const sample = await HostBridge.executeCosmology({
        op: "cosmology.state",
        params: { t: 631_152_000 },
      });
      if (!sample || typeof sample !== "object") {
        throw new Error("cosmology.state returned empty result");
      }
    } catch (probeError) {
      const message =
        probeError instanceof Error ? probeError.message : String(probeError);
      stageFail(STAGE.COSMOLOGY_STATE, message);
      throw probeError;
    }

    stagePass(STAGE.LOAD_PYODIDE, "WebView loadPyodide complete");
    stagePass(STAGE.PYTHON_READY);
    stagePass(STAGE.RUNTIME_BUNDLE_MOUNTED, paths.indexURL);
    stagePass(STAGE.COSMOLOGY_IMPORTED);

    return createHostProxy();
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    stageFail(STAGE.LOAD_PYODIDE, message);
    throw error;
  }
}
