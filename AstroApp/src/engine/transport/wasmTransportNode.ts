/**
 * Reference Transport Layer — Node/test WASM forward (parity and CI simulation).
 *
 * NOT part of production runtime execution.
 */

import { createHash } from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  executeWasmQuery,
  instantiateWasmEngine,
  type WasmEngineInstance,
} from "@/engine/wasmEngineCore";
import type {
  AevaranEngineTransport,
  AevaranPlatformId,
  EngineResponse,
} from "@/engine/transport/aevaran_engine_transport_interface";
import { parseContractEnvelope } from "@/shared/contractValidator";

let wasmInstance: WasmEngineInstance | null = null;

export function canonicalEnvelopeHash(raw: string): string {
  const envelope = JSON.parse(raw) as Record<string, unknown>;
  const canonical = JSON.stringify(envelope, Object.keys(envelope).sort());
  return createHash("sha256").update(canonical).digest("hex");
}

export async function loadNodeWasmInstance(wasmPath: string): Promise<WasmEngineInstance> {
  if (wasmInstance) return wasmInstance;
  const bytes = await fs.promises.readFile(wasmPath);
  const buffer = bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
  wasmInstance = await instantiateWasmEngine(buffer);
  return wasmInstance;
}

export function resetNodeWasmForTests(): void {
  wasmInstance = null;
}

export async function forwardNodeWasmQuery(
  op: string,
  params: Record<string, unknown>,
  wasmPath: string,
): Promise<EngineResponse> {
  const instance = await loadNodeWasmInstance(wasmPath);
  const wire = JSON.stringify({ op, params });
  const raw = executeWasmQuery(instance, wire);
  const envelope = parseContractEnvelope(raw);
  return {
    status: envelope.status,
    raw,
    envelope,
    envelope_hash: canonicalEnvelopeHash(raw),
  };
}

export function createNodePlatformTransport(
  platform: AevaranPlatformId,
  wasmPath: string,
): AevaranEngineTransport {
  return {
    platform,
    query: (op, params) => forwardNodeWasmQuery(op, params ?? {}, wasmPath),
  };
}

export function defaultWasmPath(): string {
  const here = path.dirname(fileURLToPath(import.meta.url));
  return path.resolve(here, "../../../assets/wasm/engine.wasm");
}
