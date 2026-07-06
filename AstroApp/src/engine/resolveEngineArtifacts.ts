/**
 * Aevara Artifact Resolver — UAEC contract loader (Phase 03).
 *
 * Loads pre-built unified artifacts only. No environment guessing or fallback paths.
 * Integrity hints route through artifactPolicy (RELAXED).
 */

import { Platform } from "react-native";

import aevaraStateBundled from "@/assets/aevara_state.json";
import wasmManifestBundled from "@/assets/wasmManifest.json";
import type { AevaraState } from "@/engine/aevaraState";
import {
  errorArtifact,
  markArtifactPolicyChecked,
  resetArtifactPolicyForTests,
  warnArtifact,
} from "@/engine/policy/artifactPolicy";

export type { AevaraState } from "@/engine/aevaraState";

/** UAEC contract paths — identical logical layout in every shell. */
export const UAEC_PATHS = {
  wasm: "/assets/wasm/engine.wasm",
  manifest: "/assets/wasmManifest.json",
  state: "/assets/aevara_state.json",
} as const;

const WASM_MAGIC = new Uint8Array([0x00, 0x61, 0x73, 0x6d]);

export type WasmManifest = {
  contract_version?: string;
  wasm_engine_version?: string;
  wasm_engine_sha256?: string;
  artifact?: string;
  entry_export?: string;
  golden_lookup_keys?: string[];
};

export type EngineArtifactSource = "expo" | "web" | "tauri" | "dev" | "static";

export type EngineArtifacts = {
  engineWasm: ArrayBuffer;
  wasmManifest: WasmManifest;
  aevaraState: AevaraState;
  integrity?: {
    wasmShaMatch?: boolean;
    stateMatch?: boolean;
  };
  source: EngineArtifactSource;
};

let cachedArtifacts: EngineArtifacts | null = null;

function isWebShell(): boolean {
  return typeof window !== "undefined";
}

function resolveAssetUrl(relativePath: string): string {
  if (isWebShell() && window.location?.href) {
    return new URL(relativePath, window.location.href).href;
  }
  return relativePath;
}

function labelSource(): EngineArtifactSource {
  if (Platform.OS !== "web") {
    return "expo";
  }
  const host = window.location?.hostname ?? "";
  if (host === "tauri.localhost" || host === "ipc.localhost") {
    return "tauri";
  }
  if (typeof (window as Window & { __TAURI__?: unknown }).__TAURI__ !== "undefined") {
    return "tauri";
  }
  return "web";
}

async function sha256HexBuffer(buffer: ArrayBuffer): Promise<string | null> {
  if (typeof crypto === "undefined" || !crypto.subtle) {
    return null;
  }
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  return [...new Uint8Array(digest)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function isValidWasmBytes(bytes: ArrayBuffer): boolean {
  if (bytes.byteLength < WASM_MAGIC.length) {
    return false;
  }
  const head = new Uint8Array(bytes, 0, WASM_MAGIC.length);
  return WASM_MAGIC.every((byte, index) => head[index] === byte);
}

async function fetchRequiredArrayBuffer(relativePath: string): Promise<ArrayBuffer> {
  const url = resolveAssetUrl(relativePath);
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`[Aevara] UAEC artifact missing at ${relativePath} (${response.status})`);
  }
  return response.arrayBuffer();
}

async function loadWasmFromUaecBundle(): Promise<ArrayBuffer> {
  if (Platform.OS === "web") {
    return fetchRequiredArrayBuffer(UAEC_PATHS.wasm);
  }

  const { Asset } = await import("expo-asset");
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const wasmModule = require("../../assets/wasm/engine.wasm");
  const asset = Asset.fromModule(wasmModule);
  await asset.downloadAsync();
  if (!asset.localUri) {
    throw new Error("[Aevara] UAEC engine.wasm has no localUri — rebuild UAEC bundle");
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

async function loadWasmFromNodePath(path: string): Promise<ArrayBuffer> {
  const fs = await import("node:fs/promises");
  const buf = await fs.readFile(path);
  return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
}

function loadManifestFromUaecBundle(): WasmManifest {
  return wasmManifestBundled as WasmManifest;
}

function loadStateFromUaecBundle(): AevaraState {
  return aevaraStateBundled as AevaraState;
}

async function applyArtifactPolicyChecks(
  engineWasm: ArrayBuffer,
  wasmManifest: WasmManifest,
  aevaraState: AevaraState,
): Promise<EngineArtifacts["integrity"]> {
  if (!engineWasm.byteLength) {
    errorArtifact("WASM", "engine.wasm missing — runtime cannot start");
    throw new Error("WASM_FATAL_MISSING");
  }

  if (!isValidWasmBytes(engineWasm)) {
    errorArtifact("WASM", "Invalid WASM binary detected (missing \\0asm header)");
    throw new Error("WASM_FATAL_INVALID_BINARY");
  }

  const integrity: NonNullable<EngineArtifacts["integrity"]> = {};

  const expectedWasmSha = wasmManifest.wasm_engine_sha256;
  if (expectedWasmSha) {
    const liveSha = await sha256HexBuffer(engineWasm);
    if (liveSha) {
      integrity.wasmShaMatch = liveSha === expectedWasmSha;
      if (!integrity.wasmShaMatch) {
        warnArtifact("WASM", "WASM SHA mismatch detected", expectedWasmSha, liveSha);
      }
    }
  }

  integrity.stateMatch = wasmManifest.wasm_engine_sha256 === aevaraState.wasm_sha256;
  if (!integrity.stateMatch) {
    warnArtifact(
      "STATE",
      "Aevara state mismatch with WASM manifest",
      wasmManifest.wasm_engine_sha256,
      aevaraState.wasm_sha256,
    );
  }

  if (
    wasmManifest.contract_version &&
    wasmManifest.contract_version !== aevaraState.engine_contract_version
  ) {
    warnArtifact(
      "MANIFEST",
      "Contract version mismatch between manifest and aevara_state",
      aevaraState.engine_contract_version,
      wasmManifest.contract_version,
    );
  }

  if (aevaraState.schema !== "orae-aevara-state/v1") {
    warnArtifact("STATE", `unexpected aevara state schema: ${aevaraState.schema}`);
  }

  if (aevaraState.utc_policy_signature !== "orae_host_utc_unix_ms+cosmology_transport_constants:v1") {
    warnArtifact(
      "STATE",
      "UTC policy signature mismatch — temporal authority drift",
      "orae_host_utc_unix_ms+cosmology_transport_constants:v1",
      aevaraState.utc_policy_signature,
    );
  }

  markArtifactPolicyChecked();
  return integrity;
}

/** Load UAEC contract artifacts (cached). Node tests may pass wasmPath override. */
export async function resolveEngineArtifacts(options?: {
  wasmPath?: string;
}): Promise<EngineArtifacts> {
  if (cachedArtifacts && !options?.wasmPath) {
    return cachedArtifacts;
  }

  const source = labelSource();
  const engineWasm = options?.wasmPath
    ? await loadWasmFromNodePath(options.wasmPath)
    : await loadWasmFromUaecBundle();
  const wasmManifest = loadManifestFromUaecBundle();
  const aevaraState = loadStateFromUaecBundle();
  const integrity = await applyArtifactPolicyChecks(engineWasm, wasmManifest, aevaraState);

  const artifacts: EngineArtifacts = {
    engineWasm,
    wasmManifest,
    aevaraState,
    integrity,
    source,
  };

  if (!options?.wasmPath) {
    cachedArtifacts = artifacts;
  }
  return artifacts;
}

export function getCachedEngineArtifacts(): EngineArtifacts | null {
  return cachedArtifacts;
}

export function resetEngineArtifactsCacheForTests(): void {
  cachedArtifacts = null;
  resetArtifactPolicyForTests();
}
