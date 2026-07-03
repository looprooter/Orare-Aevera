/**
 * WASM engine loader — Active Runtime Transport (Phase 25.C5 / 26C P0).
 *
 * Part of: runtimeEntry → wasmMobileRuntime → wasmLoader → wasmEngineCore → engine.wasm
 *
 * wasmManifest.json is build-time metadata; SHA integrity is validated at CI only, not at load.
 */

import { Platform } from "react-native";

import wasmManifest from "@/assets/wasmManifest.json";
import { isWasmRuntime } from "@/config/runtimeMode";
import { assertOfflineMode } from "@/engine/offlineGuard";
import { verifyAevaranLockState } from "@/platform/aevaraState";
import { resolveInstallRoot } from "@/runtime/installRoot";
import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";
import {
  executeWasmQuery,
  instantiateWasmEngine,
  type WasmEngineInstance,
} from "@/engine/wasmEngineCore";

export { WASM_INPUT_OFFSET } from "@/engine/wasmEngineCore";
export type { WasmEngineInstance } from "@/engine/wasmEngineCore";

let cachedInstance: WasmEngineInstance | null = null;

const WEB_WASM_PATHS = isWasmRuntime()
  ? ["/assets/wasm/engine.wasm"]
  : [
      "assets/wasm/engine.wasm",
      "./assets/wasm/engine.wasm",
      "/assets/wasm/engine.wasm",
    ];

async function sha256HexBuffer(buffer: ArrayBuffer): Promise<string> {
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function assertSingleCertifiedWasm(bytes: ArrayBuffer): Promise<void> {
  if (!isWasmRuntime()) {
    return;
  }
  const root = await resolveInstallRoot();
  const expected =
    root.manifest?.wasm_sha256 ??
    (wasmManifest as { wasm_engine_sha256?: string }).wasm_engine_sha256;
  if (!expected) {
    throw new RuntimeDeterminismError("missing certified wasm SHA256 for runtime load");
  }
  const live = await sha256HexBuffer(bytes);
  if (live !== expected) {
    throw new RuntimeDeterminismError(
      `WASM hash mismatch — expected certified ${expected}, got ${live}`,
    );
  }
}

async function loadWasmBytesFromPath(path: string): Promise<ArrayBuffer> {
  if (typeof process !== "undefined" && process.versions?.node) {
    const fs = await import("node:fs/promises");
    const buf = await fs.readFile(path);
    return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
  }
  throw new Error(`Cannot load WASM from path in this environment: ${path}`);
}

function resolveWebWasmUrl(relativePath: string): string {
  if (typeof window !== "undefined" && window.location?.href) {
    return new URL(relativePath, window.location.href).href;
  }
  return relativePath;
}

async function loadWasmBytesFromWebExport(): Promise<ArrayBuffer> {
  assertOfflineMode("wasmLoader");
  let lastError: Error | null = null;
  const candidates = WEB_WASM_PATHS;
  if (isWasmRuntime() && candidates.length !== 1) {
    throw new RuntimeDeterminismError(
      `multiple WASM load candidates forbidden in production: ${candidates.join(", ")}`,
    );
  }
  for (const relativePath of candidates) {
    const url = resolveWebWasmUrl(relativePath);
    try {
      const response = await fetch(url);
      if (!response.ok) {
        lastError = new Error(`Failed to load WASM at ${url} (${response.status})`);
        continue;
      }
      return response.arrayBuffer();
    } catch (err) {
      lastError = err instanceof Error ? err : new Error(String(err));
    }
  }
  throw lastError ?? new Error("Failed to load bundled WASM engine asset");
}

async function loadWasmBytesFromBundle(): Promise<ArrayBuffer> {
  assertOfflineMode("wasmLoader");

  if (Platform.OS === "web") {
    return loadWasmBytesFromWebExport();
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
  if (!options?.wasmPath && isWasmRuntime()) {
    verifyAevaranLockState();
  }
  if (cachedInstance && !options?.wasmPath) {
    return cachedInstance;
  }

  const bytes = options?.wasmPath
    ? await loadWasmBytesFromPath(options.wasmPath)
    : await loadWasmBytesFromBundle();

  if (!options?.wasmPath) {
    await assertSingleCertifiedWasm(bytes);
  }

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
