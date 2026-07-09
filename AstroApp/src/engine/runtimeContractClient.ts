/**
 * Application SDK — RuntimeContractClient (Phase R-5C).
 *
 * Single application execution surface for contract ops in WASM/release mode.
 * UI → facade → RuntimeContractClient → RuntimeKernel.executeQuery()
 *
 * Owns: envelope parsing, contract validation, offline guards, UAEC/browser adaptation.
 * Does not own: runtime lifecycle, routing, runtime truth, or backend management.
 */

import { isWasmRuntime } from "@/config/runtimeMode";
import { assertOfflineMode, installOfflineFetchGuard } from "@/engine/offlineGuard";
import { enforceIOSOfflineRuntime } from "@/engine/offlineGuardIOS";
import { parseEngineResponse } from "@/engine/responseParse";
import { getRuntimeKernel } from "@/engine/runtime/kernel";
import { resetRuntimeKernelForTests } from "@/engine/runtime/kernel/RuntimeKernel";
import type { HealthResponse } from "@/engine/types";
import { getUaecBrowserHealth, isUaecBrowserShell } from "@/engine/uaecHealth";
import { debugLogWasmEngineResolve } from "@/engine/wasmEngine";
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

let clientInstance: RuntimeContractClient | null = null;

export class RuntimeContractClient {
  async query<T>(op: string, params: Record<string, unknown> = {}): Promise<T> {
    if (!isWasmRuntime()) {
      throw new Error("RuntimeContractClient is wasm-runtime only");
    }
    assertOfflineMode("runtimeContractClient");
    installOfflineFetchGuard();

    if (op === "health" && isUaecBrowserShell()) {
      return (await getUaecBrowserHealth()) as T;
    }

    debugLogWasmEngineResolve(op, params);
    const raw = await getRuntimeKernel().executeQuery(op, params);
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

  getHealth(): Promise<HealthResponse> {
    return isUaecBrowserShell()
      ? getUaecBrowserHealth()
      : this.query<HealthResponse>("health");
  }

  getCosmologyLive(t?: number): Promise<CosmologyLiveResponse> {
    return this.query<CosmologyLiveResponse>(
      "cosmology.live",
      t !== undefined ? { t } : {},
    );
  }

  getCalendar(): Promise<CalendarNowResponse> {
    return this.query<CalendarNowResponse>("calendar.now");
  }
}

/** Shared production contract client — WASM/release execution shell. */
export function getRuntimeContractClient(): RuntimeContractClient {
  if (!clientInstance) {
    enforceIOSOfflineRuntime("getRuntimeContractClient");
    installOfflineFetchGuard();
    clientInstance = new RuntimeContractClient();
  }
  return clientInstance;
}

/** Test hook — clear contract client and kernel singletons. */
export function resetRuntimeContractClientForTests(): void {
  clientInstance = null;
  resetRuntimeKernelForTests();
}

/** Parse legacy bridge response for tests comparing against Python reference. */
export function parseContractClientResponse<T>(raw: string): T {
  return parseEngineResponse<T>(raw);
}
