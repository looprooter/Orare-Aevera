/**
 * Application SDK facade — typed contract shortcuts for UI (Phase R-5C).
 *
 * Production: facade → RuntimeContractClient → RuntimeKernel.executeQuery()
 * Dev: facade → devTransport (reference HTTP — not Runtime 1.0)
 */

import { getRuntimeMode } from "@/config/runtimeMode";
import { createDevEngine } from "@/engine/devTransport";
import type { EngineFacade } from "@/engine/types";
import { getRuntimeContractClient } from "@/engine/runtimeContractClient";

let devEngine: EngineFacade | null = null;

function getDevEngine(): EngineFacade {
  if (!devEngine) {
    devEngine = createDevEngine();
  }
  return devEngine;
}

async function executeQuery<T>(
  op: string,
  params: Record<string, unknown> = {},
): Promise<T> {
  if (getRuntimeMode() === "dev") {
    return getDevEngine().apiGet<T>(op, params);
  }
  return getRuntimeContractClient().query<T>(op, params);
}

export async function getCalendar() {
  return executeQuery("calendar.now");
}

export async function getHealth() {
  return executeQuery("health");
}

export async function getCosmologyLive(t?: number) {
  return executeQuery("cosmology.live", t !== undefined ? { t } : {});
}

export async function apiGet<T>(op: string, params?: Record<string, unknown>): Promise<T> {
  return executeQuery<T>(op, params ?? {});
}

/** Test hook — reset dev engine singleton. */
export function resetFacadeForTests(): void {
  devEngine = null;
}
