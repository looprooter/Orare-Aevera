/**
 * Platform-agnostic WASM engine_query FFI (Phase 5F — calendar transport only).
 */

export const WASM_INPUT_OFFSET = 8;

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

function buildHostImports(): WebAssembly.Imports {
  return {
    orae_host: {
      orae_host_utc_unix_ms: (): number => Date.now(),
    },
  };
}

export async function instantiateWasmEngine(bytes: ArrayBuffer): Promise<WasmEngineInstance> {
  ensureWebAssemblyAvailable();
  const imports = buildHostImports();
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

  const memory = mem;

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
