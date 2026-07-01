/**
 * Reference Transport Layer — shared WASM forward helper (Phase 8).
 *
 * Used by platform/transports/* for parity and simulation only.
 * NOT part of the Active Runtime Transport chain (see wasmMobileRuntime.ts).
 */

import { callWasmEngine } from "@/engine/wasmLoader";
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
  const raw = await callWasmEngine(wire);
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
