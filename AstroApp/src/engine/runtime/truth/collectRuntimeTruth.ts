/**
 * Canonical runtime truth collection — Phase R-4C.
 *
 * Single read path for observers: RuntimeKernel.status() + health().
 */

import { getRuntimeKernel } from "@/engine/runtime/kernel/RuntimeKernel";
import type { RuntimeHealth, RuntimeStatus } from "@/engine/runtime/kernel/RuntimeStatus";

export type RuntimeTruthSnapshot = {
  status: RuntimeStatus;
  health: RuntimeHealth;
};

/** Read structural + operational truth from the certified lifecycle owner. */
export async function collectRuntimeTruth(): Promise<RuntimeTruthSnapshot> {
  const kernel = getRuntimeKernel();
  return {
    status: kernel.status(),
    health: await kernel.health(),
  };
}
