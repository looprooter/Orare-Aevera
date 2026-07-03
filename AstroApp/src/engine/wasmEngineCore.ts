/**
 * Platform-agnostic WASM engine_query FFI (Phase 25.C5 / 10.9D host mirror).
 */

import { resolveHostEngineQuery } from "@/engine/hostEngineQuery";

export const WASM_INPUT_OFFSET = 8;

const HOST_QUERY_OK = 1;
const HOST_QUERY_UNAVAILABLE = 0;
const HOST_QUERY_ERROR = -1;

export type WasmEngineInstance = {
  memory: WebAssembly.Memory;
  engineQuery: (inputPtr: number, inputLen: number) => number;
  engineQueryOutputPtr: () => number;
};

export function ensureWebAssemblyAvailable(): void {
  if (typeof WebAssembly === "undefined") {
    throw new Error("WebAssembly is not available in this runtime");
  }
}

function buildHostImports(getMemory: () => WebAssembly.Memory): WebAssembly.Imports {
  return {
    orae_host: {
      orae_host_utc_unix_ms: (): number => Date.now(),
      orae_host_engine_query: (
        inputPtr: number,
        inputLen: number,
        outputPtr: number,
        outputCap: number,
      ): number => {
        const memory = getMemory();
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
        const bytes = new TextEncoder().encode(envelope);
        if (bytes.length + 1 > outputCap) {
          return HOST_QUERY_ERROR;
        }
        view.set(bytes, outputPtr);
        view[outputPtr + bytes.length] = 0;
        return HOST_QUERY_OK;
      },
    },
  };
}

export async function instantiateWasmEngine(bytes: ArrayBuffer): Promise<WasmEngineInstance> {
  ensureWebAssemblyAvailable();
  let memory!: WebAssembly.Memory;
  const imports = buildHostImports(() => memory);
  const { instance } = await WebAssembly.instantiate(bytes, imports);
  const exports = instance.exports as Record<string, WebAssembly.ExportValue>;

  const mem = exports.memory;
  const engineQuery = exports.engine_query;
  const outputPtrFn = exports.engine_query_output_ptr;

  if (!(mem instanceof WebAssembly.Memory)) {
    throw new Error("WASM module missing memory export");
  }
  if (typeof engineQuery !== "function") {
    throw new Error("WASM module missing engine_query export");
  }
  if (typeof outputPtrFn !== "function") {
    throw new Error("WASM module missing engine_query_output_ptr export");
  }

  memory = mem;

  return {
    memory,
    engineQuery: engineQuery as (inputPtr: number, inputLen: number) => number,
    engineQueryOutputPtr: outputPtrFn as () => number,
  };
}

function readWasmOutputBuffer(instance: WasmEngineInstance, outLen: number): string {
  const outPtr = instance.engineQueryOutputPtr();
  const view = new Uint8Array(instance.memory.buffer);
  return new TextDecoder().decode(view.slice(outPtr, outPtr + outLen));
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
  if (outLen <= 0) {
    throw new Error("WASM engine_query returned empty output");
  }

  return readWasmOutputBuffer(instance, outLen);
}
