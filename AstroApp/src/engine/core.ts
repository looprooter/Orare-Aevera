import { getRuntimeMode, isOfflineRuntime } from "@/config/runtimeMode";
import { createDevEngine } from "@/engine/devTransport";
import { createEmbeddedEngine } from "@/engine/embeddedTransport";
import { installOfflineFetchGuard } from "@/engine/offlineGuard";
import { enforceIOSOfflineRuntime } from "@/engine/offlineGuardIOS";
import { createWasmMobileEngine } from "@/engine/wasmMobileRuntime";
import type { EngineFacade } from "@/engine/types";

let engineInstance: EngineFacade | null = null;

/** Unified engine access — dev / release / wasm (Phase 25.C5). */
export function getEngine(): EngineFacade {
  if (!engineInstance) {
    const mode = getRuntimeMode();
    if (mode === "dev") {
      engineInstance = createDevEngine();
    } else if (mode === "wasm") {
      enforceIOSOfflineRuntime("getEngine");
      installOfflineFetchGuard();
      engineInstance = createWasmMobileEngine();
    } else {
      engineInstance = createEmbeddedEngine();
    }
  }
  return engineInstance;
}

export function resetEngineForTests(): void {
  engineInstance = null;
}

export { isOfflineRuntime };
