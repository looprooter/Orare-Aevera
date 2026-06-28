/**
 * Mobile WASM engine runtime (Phase 25.C5).
 * RELEASE / WASM MODE ONLY — local bundled engine.wasm, no HTTP.
 */

import { isWasmRuntime } from "@/config/runtimeMode";
import { assertOfflineMode, installOfflineFetchGuard } from "@/engine/offlineGuard";
import { parseEngineResponse } from "@/engine/responseParse";
import type { EngineFacade, EngineTransport } from "@/engine/types";
import { callWasmEngine } from "@/engine/wasmLoader";
import {
  canonicalizeJson,
  contractRequestJson,
  normalizeContractInput,
  parseContractEnvelope,
  validateContractOutput,
} from "@/shared/contractValidator";
import type { CalendarNowResponse } from "@/types/calendar";
import type { CosmologyLiveResponse, ObservatoryPlatforms } from "@/types/cosmologyLive";

export class WasmMobileTransport implements EngineTransport {
  async query<T>(op: string, params: Record<string, unknown> = {}): Promise<T> {
    if (!isWasmRuntime()) {
      throw new Error("WasmMobileTransport is wasm-runtime only");
    }
    assertOfflineMode("wasmMobileRuntime");
    installOfflineFetchGuard();

    const request = contractRequestJson(op, params);
    const raw = await callWasmEngine(request);
    const envelope = parseContractEnvelope<T>(raw);

    if (envelope.status !== "ok") {
      throw new Error(envelope.error ?? "WASM engine query failed");
    }

    validateContractOutput(envelope);
    return envelope.result;
  }
}

export function createWasmMobileEngine(): EngineFacade {
  if (!isWasmRuntime()) {
    throw new Error("createWasmMobileEngine() requires EXPO_PUBLIC_RUNTIME_MODE=wasm");
  }
  installOfflineFetchGuard();
  const transport = new WasmMobileTransport();

  return {
    getHealth: () => transport.query("health"),
    getCosmologyLive: (t?) =>
      transport.query("cosmology.live", t !== undefined ? { t } : {}),
    getObservatory: async (t?) => {
      const live = await transport.query<CosmologyLiveResponse>(
        "cosmology.live",
        t !== undefined ? { t } : {},
      );
      return live.view_model.observatory as ObservatoryPlatforms;
    },
    getCalendar: () => transport.query<CalendarNowResponse>("calendar.now"),
    apiGet: (op, params) => transport.query(op, params),
  };
}

/** Execute contract v1 input and return canonical envelope JSON (parity / tests). */
export async function wasmMobileQueryRaw(input: Record<string, unknown>): Promise<string> {
  const normalized = normalizeContractInput(input);
  const canonicalIn = contractRequestJson(normalized.op, normalized.params);
  const raw = await callWasmEngine(canonicalIn);
  const envelope = parseContractEnvelope(raw);
  validateContractOutput(envelope);
  return canonicalizeJson(envelope);
}

/** Parse legacy bridge response for tests comparing against Python reference. */
export function parseWasmMobileResponse<T>(raw: string): T {
  return parseEngineResponse<T>(raw);
}
