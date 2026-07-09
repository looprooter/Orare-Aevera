/**
 * Reference Transport Layer — shared WASM forward helper (Phase 8).
 *
 * Used by Node parity tests only (wasmTransportNode.ts).
 * NOT part of the production execution chain (see runtimeContractClient.ts).
 */

import { calendarCallWasmEngine } from "@/engine/runtime/backends/calendarBackend";
import type {
  AevaranEngineTransport,
  AevaranPlatformId,
  EngineResponse,
} from "@/engine/transport/aevaran_engine_transport_interface";
import { parseContractEnvelope } from "@/shared/contractValidator";

/** Stable envelope fingerprint for parity comparison (no crypto dependency). */
export function envelopeFingerprint(raw: string): string {
  return raw.replace(/\s+/g, "");
}

export async function forwardWasmQuery(
  op: string,
  params: Record<string, unknown>,
): Promise<EngineResponse> {
  const wire = JSON.stringify({ op, params });
  const raw = await calendarCallWasmEngine(wire);
  const envelope = parseContractEnvelope(raw);
  return {
    status: envelope.status,
    raw,
    envelope,
    envelope_hash: envelopeFingerprint(raw),
  };
}

export function createPlatformWasmTransport(platform: AevaranPlatformId): AevaranEngineTransport {
  return {
    platform,
    query: (op, params) => forwardWasmQuery(op, params ?? {}),
  };
}
