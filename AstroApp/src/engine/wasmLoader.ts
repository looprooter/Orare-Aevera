/**
 * WASM engine loader for mobile (Phase 25.C5).
 * Loads bundled engine.wasm and exposes engine_query FFI.
 */

import { Platform } from "react-native";

import wasmManifest from "@/assets/wasmManifest.json";
import { assertOfflineMode } from "@/engine/offlineGuard";
import {
  executeWasmQuery,
  instantiateWasmEngine,
  type WasmEngineInstance,
} from "@/engine/wasmEngineCore";

export { WASM_INPUT_OFFSET } from "@/engine/wasmEngineCore";
export type { WasmEngineInstance } from "@/engine/wasmEngineCore";

let cachedInstance: WasmEngineInstance | null = null;

async function loadWasmBytesFromPath(path: string): Promise<ArrayBuffer> {
  if (typeof process !== "undefined" && process.versions?.node) {
    const fs = await import("node:fs/promises");
    const buf = await fs.readFile(path);
    return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  }
  throw new Error(`Cannot load WASM from path in this environment: ${path}`);
}

async function loadWasmBytesFromBundle(): Promise<ArrayBuffer> {
  assertOfflineMode("wasmLoader");

  if (Platform.OS === "web") {
    const response = await fetch("/assets/wasm/engine.wasm");
    if (!response.ok) {
      throw new Error(`Failed to load bundled WASM asset (${response.status})`);
    }
    return response.arrayBuffer();
  }

  const { Asset } = await import("expo-asset");
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const wasmModule = require("../../assets/wasm/engine.wasm");
  const asset = Asset.fromModule(wasmModule);
  await asset.downloadAsync();
  if (!asset.localUri) {
    throw new Error("Bundled WASM asset has no localUri — run scripts/stage_mobile_wasm.py");
  }

  const { readAsStringAsync, EncodingType } = await import("expo-file-system/legacy");
  const base64 = await readAsStringAsync(asset.localUri, {
    encoding: EncodingType.Base64,
  });
  const binary = atob(base64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i += 1) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes.buffer;
}

export async function loadWasmEngine(options?: {
  wasmPath?: string;
}): Promise<WasmEngineInstance> {
  if (cachedInstance && !options?.wasmPath) {
    return cachedInstance;
  }

  const bytes = options?.wasmPath
    ? await loadWasmBytesFromPath(options.wasmPath)
    : await loadWasmBytesFromBundle();

  const instance = await instantiateWasmEngine(bytes);
  if (!options?.wasmPath) {
    cachedInstance = instance;
  }
  return instance;
}

export async function callWasmEngine(
  input: string,
  options?: { wasmPath?: string },
): Promise<string> {
  const instance = await loadWasmEngine(options);
  return executeWasmQuery(instance, input);
}

export function resetWasmEngineCacheForTests(): void {
  cachedInstance = null;
}

export function getWasmManifest(): typeof wasmManifest {
  return wasmManifest;
}
