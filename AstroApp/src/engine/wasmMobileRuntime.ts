/**
 * WASM mobile runtime — Active Runtime Transport (Phase 25.C5).
 *
 * This module is part of the ACTIVE runtime chain.
 * It is NOT a reference transport.
 *
 * It is the real entry into WASM execution for mobile/web/desktop shells.
 *
 * Chain: runtimeEntry.ts → wasmMobileRuntime.ts → wasmLoader.ts → resolveEngineArtifacts
 */

import { isWasmRuntime } from "@/config/runtimeMode";
import { assertOfflineMode, installOfflineFetchGuard } from "@/engine/offlineGuard";
import { parseEngineResponse } from "@/engine/responseParse";
import type { EngineFacade, EngineTransport, HealthResponse } from "@/engine/types";
import { getUaecBrowserHealth, isUaecBrowserShell } from "@/engine/uaecHealth";
import { debugLogWasmEngineResolve } from "@/engine/wasmEngine";
import { resolveEngineQuery } from "@/engine/engineTransport";
import {
  parseContractEnvelope,
  validateContractOutput,
} from "@/shared/contractValidator";
import {
  UNRESOLVED_CONTRACT_STATE,
  UnresolvedContractError,
  logUnresolvedDetails,
} from "@/lib/renderEmptyState";
import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse } from "@/types/cosmologyLive";

export class WasmMobileTransport implements EngineTransport {
  async query<T>(op: string, params: Record<string, unknown> = {}): Promise<T> {
    if (!isWasmRuntime()) {
      throw new Error("WasmMobileTransport is wasm-runtime only");
    }
    assertOfflineMode("wasmMobileRuntime");
    installOfflineFetchGuard();

    if (op === "health" && isUaecBrowserShell()) {
      return (await getUaecBrowserHealth()) as T;
    }

    debugLogWasmEngineResolve(op, params);
    const raw = await resolveEngineQuery(op, params);
    const envelope = parseContractEnvelope<T>(raw);
    debugLogWasmEngineResolve(op, params, {
      status: envelope.status,
      golden_key_hit: envelope.status === "ok",
      error_details: envelope.error_details,
    });

    if (envelope.status !== "ok") {
      if (envelope.error === UNRESOLVED_CONTRACT_STATE && envelope.error_details) {
        logUnresolvedDetails(envelope.error_details);
        throw new UnresolvedContractError(envelope.error_details);
      }
      throw new Error(envelope.error ?? "WASM engine query failed");
    }

    validateContractOutput(envelope);
    return envelope.result;
  }
}

function passParams(t?: number): Record<string, unknown> {
  return t !== undefined ? { t } : {};
}

export function createWasmMobileEngine(): EngineFacade {
  if (!isWasmRuntime()) {
    throw new Error("createWasmMobileEngine() requires EXPO_PUBLIC_RUNTIME_MODE=wasm");
  }
  installOfflineFetchGuard();
  const transport = new WasmMobileTransport();

  return {
    getHealth: (): Promise<HealthResponse> =>
      isUaecBrowserShell() ? getUaecBrowserHealth() : transport.query<HealthResponse>("health"),
    getCosmologyLive: (t?) =>
      transport.query<CosmologyLiveResponse>("cosmology.live", passParams(t)),
    getCalendar: () => transport.query<CalendarNowResponse>("calendar.now"),
    apiGet: (op, params) => transport.query(op, params ?? {}),
  };
}

/** Execute contract v1 input and return canonical envelope JSON (parity / tests). */
export async function wasmMobileQueryRaw(input: Record<string, unknown>): Promise<string> {
  const op = String(input.op ?? input.operation ?? "unknown");
  const params = (input.params ?? {}) as Record<string, unknown>;
  const raw = await resolveEngineQuery(op, params);
  const envelope = parseContractEnvelope(raw);
  validateContractOutput(envelope);
  return JSON.stringify(envelope);
}

/** Parse legacy bridge response for tests comparing against Python reference. */
export function parseWasmMobileResponse<T>(raw: string): T {
  return parseEngineResponse<T>(raw);
}
