import { getRuntimeMode, isOfflineRuntime } from "@/config/runtimeMode";
import { createDevEngine } from "@/engine/devTransport";
import { installOfflineFetchGuard } from "@/engine/offlineGuard";
import { enforceIOSOfflineRuntime } from "@/engine/offlineGuardIOS";
import { createWasmMobileEngine } from "@/engine/wasmMobileRuntime";
import type { EngineFacade } from "@/engine/types";

let engineInstance: EngineFacade | null = null;

/** Unified engine access — dev HTTP vs WASM-only production (Phase 26B). */
export function getEngine(): EngineFacade {
  if (!engineInstance) {
    const mode = getRuntimeMode();
    if (mode === "dev") {
      engineInstance = createDevEngine();
    } else {
      enforceIOSOfflineRuntime("getEngine");
      installOfflineFetchGuard();
      engineInstance = createWasmMobileEngine();
    }
  }
  return engineInstance;
}

export function resetEngineForTests(): void {
  engineInstance = null;
}

export { isOfflineRuntime };
