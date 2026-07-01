/**
 * Platform-agnostic WASM engine_query FFI (Phase 25.C5).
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

export async function instantiateWasmEngine(bytes: ArrayBuffer): Promise<WasmEngineInstance> {
  ensureWebAssemblyAvailable();
  const { instance } = await WebAssembly.instantiate(bytes, {});
  const exports = instance.exports as Record<string, WebAssembly.ExportValue>;

  const memory = exports.memory;
  const engineQuery = exports.engine_query;
  const outputPtrFn = exports.engine_query_output_ptr;

  if (!(memory instanceof WebAssembly.Memory)) {
    throw new Error("WASM module missing memory export");
  }
  if (typeof engineQuery !== "function") {
    throw new Error("WASM module missing engine_query export");
  }
  if (typeof outputPtrFn !== "function") {
    throw new Error("WASM module missing engine_query_output_ptr export");
  }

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
