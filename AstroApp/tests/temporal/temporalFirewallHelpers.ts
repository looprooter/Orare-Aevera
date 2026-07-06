/**
 * Phase 10.9E — shared helpers for temporal regression firewall tests.
 */

import fs from "node:fs";
import path from "node:path";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";

import type { WasmEngineInstance } from "../../src/engine/wasmEngineCore";
import { WASM_INPUT_OFFSET } from "../../src/engine/wasmEngineCore";
import { resolveHostEngineQuery, setHostEngineQueryOverride } from "../../src/engine/hostEngineQuery";

export const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../../..");

/** Loaded from wasm/generated/transport_constants.manifest.json — COSMOLOGY-synchronized. */
function loadTransportMayanEpochUnixMs(): number {
  const manifestPath = path.join(
    REPO_ROOT,
    "wasm/generated/transport_constants.manifest.json",
  );
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8")) as {
    constants?: { MAYAN_EPOCH_UNIX_MS?: { value?: number } };
  };
  const value = manifest.constants?.MAYAN_EPOCH_UNIX_MS?.value;
  if (typeof value !== "number") {
    throw new Error(`missing MAYAN_EPOCH_UNIX_MS in ${manifestPath}`);
  }
  return value;
}

export const WASM_MAYAN_EPOCH_UNIX_MS = loadTransportMayanEpochUnixMs();

export const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");
export const DIST_WASM_PATH = path.join(REPO_ROOT, "dist/wasm/engine.wasm");
export const PACK_PATH = path.join(REPO_ROOT, "wasm/calendar/artifact_pack.json");
export const GOLDEN_PATH = path.join(REPO_ROOT, "wasm/golden/canonical_outputs.json");

export const HOST_QUERY_OK = 1;
export const HOST_QUERY_UNAVAILABLE = 0;
export const HOST_QUERY_ERROR = -1;

export type ContractEnvelope = {
  status: string;
  error?: string;
  result?: Record<string, unknown>;
};

export function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

export function mayanAtomicSFromUtcMs(utcMs: number): number {
  return (utcMs - WASM_MAYAN_EPOCH_UNIX_MS) / 1000;
}

export function readPackNowFixture(): { mayan_atomic_s: number } {
  const pack = JSON.parse(fs.readFileSync(PACK_PATH, "utf8")) as {
    now?: { mayan_atomic_s?: number };
  };
  const t = pack.now?.mayan_atomic_s;
  assert(typeof t === "number", "artifact pack must embed certification now fixture");
  return { mayan_atomic_s: t };
}

export function readGoldenEnvelope(op: string, params: Record<string, unknown>): ContractEnvelope | null {
  const golden = JSON.parse(fs.readFileSync(GOLDEN_PATH, "utf8")) as Record<string, string>;
  const key = JSON.stringify({ op, params });
  const raw = golden[key];
  if (!raw) {
    return null;
  }
  return JSON.parse(raw) as ContractEnvelope;
}

export async function loadWasmBytesFromPath(wasmPath: string): Promise<ArrayBuffer> {
  const bytes = await fs.promises.readFile(wasmPath);
  return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
}

export function sha256File(filePath: string): string {
  const data = fs.readFileSync(filePath);
  return createHash("sha256").update(data).digest("hex");
}

export async function loadWasmBytes(): Promise<ArrayBuffer> {
  return loadWasmBytesFromPath(WASM_PATH);
}

/** Instantiate WASM from arbitrary path with controllable host UTC. */
export async function instantiateWithUtcClockFromPath(
  wasmPath: string,
  getUtcMs: () => number,
): Promise<WasmEngineInstance> {
  const buffer = await loadWasmBytesFromPath(wasmPath);
  let memory!: WebAssembly.Memory;
  const imports: WebAssembly.Imports = {
    orae_host: {
      orae_host_utc_unix_ms: (): number => getUtcMs(),
      orae_host_engine_query: (
        inputPtr: number,
        inputLen: number,
        outputPtr: number,
        outputCap: number,
      ): number => {
        const view = new Uint8Array(memory.buffer);
        const input = new TextDecoder().decode(view.slice(inputPtr, inputPtr + inputLen));
        const host = resolveHostEngineQuery();
        if (!host) {
          return HOST_QUERY_UNAVAILABLE;
        }
        const envelope = host(input);
        if (!envelope) {
          return HOST_QUERY_ERROR;
        }
        const out = new TextEncoder().encode(envelope);
        if (out.length + 1 > outputCap) {
          return HOST_QUERY_ERROR;
        }
        view.set(out, outputPtr);
        view[outputPtr + out.length] = 0;
        return HOST_QUERY_OK;
      },
    },
  };

  const { instance } = await WebAssembly.instantiate(buffer, imports);
  const exports = instance.exports as Record<string, WebAssembly.ExportValue>;
  const mem = exports.memory;
  const engineQuery = exports.engine_query;
  const outputPtrFn = exports.engine_query_output_ptr;

  assert(mem instanceof WebAssembly.Memory, "WASM module missing memory export");
  assert(typeof engineQuery === "function", "WASM module missing engine_query export");
  assert(typeof outputPtrFn === "function", "WASM module missing engine_query_output_ptr export");

  memory = mem;

  return {
    memory,
    engineQuery: engineQuery as (inputPtr: number, inputLen: number) => number,
    engineQueryOutputPtr: outputPtrFn as () => number,
  };
}

/** Extract semantic temporal fields for cross-platform / cross-bundle comparison. */
export function extractSemanticTemporal(
  op: string,
  envelope: ContractEnvelope,
): Record<string, unknown> {
  assert(envelope.status === "ok", `${op} must resolve for semantic extraction`);
  const result = envelope.result ?? {};

  if (op === "calendar.now") {
    const panel = result.month_panel as Record<string, unknown> | undefined;
    const header = panel?.header as Record<string, unknown> | undefined;
    return {
      mayan_atomic_s: result.mayan_atomic_s,
      zodiac_window_index: result.zodiac_window_index,
      calendar_solar_year_index: result.calendar_solar_year_index,
      month_sign: header?.zodiac_sign,
      month_label: header?.month_label,
    };
  }

  if (op === "calendar.snapshot") {
    return {
      mayan_atomic_s: result.mayan_atomic_s,
      zodiac_window_index: result.zodiac_window_index,
      calendar_solar_year_index: result.calendar_solar_year_index,
      active_solar_sign: (result.temporal_state as Record<string, unknown> | undefined)?.position
        ? ((result.temporal_state as { position?: { active_solar_sign?: unknown } }).position
            ?.active_solar_sign ?? null)
        : null,
    };
  }

  if (op === "calendar.month") {
    const header = (result.header ?? {}) as Record<string, unknown>;
    return {
      zodiac_window_index: result.zodiac_window_index,
      zodiac_sign: header.zodiac_sign,
      month_label: header.month_label,
      solar_year: header.calendar_solar_year_index,
    };
  }

  if (op === "cosmology.live") {
    const viewModel = (result.view_model ?? {}) as Record<string, unknown>;
    const meta = (viewModel.meta ?? viewModel) as Record<string, unknown>;
    const observatory = viewModel.observatory as Record<string, unknown> | undefined;
    return {
      meta_t: meta.t ?? (viewModel as { meta?: { t?: number } }).meta?.t,
      pipeline: result.pipeline,
      has_observatory: observatory != null,
      astronomy_platform: (observatory?.astronomy as Record<string, unknown> | undefined)?.platform,
      astrology_platform: (observatory?.astrology as Record<string, unknown> | undefined)?.platform,
    };
  }

  return { status: envelope.status };
}

export function semanticDigest(op: string, envelope: ContractEnvelope): string {
  return JSON.stringify(extractSemanticTemporal(op, envelope));
}

/** Instantiate WASM with controllable host UTC — validates orae_host_utc_unix_ms wiring. */
export async function instantiateWithUtcClock(
  getUtcMs: () => number,
): Promise<WasmEngineInstance> {
  return instantiateWithUtcClockFromPath(WASM_PATH, getUtcMs);
}

export function executeWasmQuery(instance: WasmEngineInstance, input: string): string {
  const payload = new TextEncoder().encode(input);
  const inputPtr = WASM_INPUT_OFFSET;
  const needed = inputPtr + payload.length;

  while (instance.memory.buffer.byteLength < needed) {
    const pages = Math.max(1, Math.ceil((needed - instance.memory.buffer.byteLength) / 65536));
    instance.memory.grow(pages);
  }

  new Uint8Array(instance.memory.buffer).set(payload, inputPtr);
  const outLen = instance.engineQuery(inputPtr, payload.length);
  assert(outLen > 0, "WASM engine_query returned empty output");

  const outPtr = instance.engineQueryOutputPtr();
  const view = new Uint8Array(instance.memory.buffer);
  return new TextDecoder().decode(view.slice(outPtr, outPtr + outLen));
}

export async function resolveOp(
  instance: WasmEngineInstance,
  op: string,
  params: Record<string, unknown> = {},
): Promise<ContractEnvelope> {
  const raw = executeWasmQuery(instance, JSON.stringify({ op, params }));
  return JSON.parse(raw) as ContractEnvelope;
}

export function readRepoFile(relativePath: string): string {
  return fs.readFileSync(path.join(REPO_ROOT, relativePath), "utf8");
}

export function assertSourceExcludes(relativePath: string, pattern: RegExp, label: string): void {
  const source = readRepoFile(relativePath);
  assert(!pattern.test(source), `${relativePath}: ${label}`);
}

export function assertSourceIncludes(relativePath: string, pattern: RegExp, label: string): void {
  const source = readRepoFile(relativePath);
  assert(pattern.test(source), `${relativePath}: ${label}`);
}

export function extractFunctionBody(source: string, fnName: string): string {
  const start = source.indexOf(`fn ${fnName}`);
  assert(start >= 0, `function ${fnName} not found`);
  let depth = 0;
  let started = false;
  let body = "";
  for (let i = start; i < source.length; i++) {
    const ch = source[i];
    body += ch;
    if (ch === "{") {
      depth += 1;
      started = true;
    } else if (ch === "}") {
      depth -= 1;
      if (started && depth === 0) {
        break;
      }
    }
  }
  return body;
}

/** Restore host override after tests that inject mocks. */
export function clearHostOverrides(): void {
  setHostEngineQueryOverride(null);
}
