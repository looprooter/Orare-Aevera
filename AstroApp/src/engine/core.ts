import { getRuntimeMode } from "@/config/runtimeMode";
import { createDevEngine } from "@/engine/devTransport";
import { createEmbeddedEngine } from "@/engine/embeddedTransport";
import type { EngineFacade } from "@/engine/types";

let engineInstance: EngineFacade | null = null;

/** Unified engine access — dev uses FastAPI; release uses embedded engine only. */
export function getEngine(): EngineFacade {
  if (!engineInstance) {
    engineInstance =
      getRuntimeMode() === "release" ? createEmbeddedEngine() : createDevEngine();
  }
  return engineInstance;
}

export function resetEngineForTests(): void {
  engineInstance = null;
}
