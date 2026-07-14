/**
 * Aevara Artifact Resolver — UAEC contract loader (Phase 03).
 *
 * Loads pre-built unified artifacts only. Release mode enforces release.lock.json
 * authority via STRICT artifact policy.
 */

import aevaraStateBundled from "@/assets/aevara_state.json";
import wasmManifestBundled from "@/assets/wasmManifest.json";
import type { AevaraState } from "@/engine/aevaraState";
import type { ResolvedRuntimeBundle, ResolvedShell } from "@/runtime/bootstrap";
import {
  allowsArtifactDiscovery,
  allowsTestFixtureOverride,
  assertArtifactDiscoveryAllowed,
  assertCertifiedRuntimeBundle,
  CERTIFIED_FIXTURE_FORBIDDEN_MESSAGE,
  getRuntimeExecutionPolicy,
} from "@/runtime/bootstrap/RuntimeExecutionPolicy";
import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";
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
  releaseLock: "/assets/release.lock.json",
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

export type ReleaseLockWasm = {
  engine_sha256: string;
  aevara_state_sha256: string;
  wasmManifest_sha256: string;
};

export type ReleaseLock = {
  schema: string;
  release_id: string;
  release_lock_signature: string;
  wasm: ReleaseLockWasm;
  parity: {
    exe_embed_matches_frontend_export: boolean;
    frontend_wasm_matches_canonical: boolean;
    manifests_aligned: boolean;
  };
};

export type EngineArtifactSource = "expo" | "web" | "tauri" | "dev" | "static";

export type EngineArtifacts = {
  engineWasm: ArrayBuffer;
  wasmManifest: WasmManifest;
  aevaraState: AevaraState;
  releaseLock?: ReleaseLock;
  integrity?: {
    wasmShaMatch?: boolean;
    stateMatch?: boolean;
    manifestShaMatch?: boolean;
    releaseLockMatch?: boolean;
  };
  source: EngineArtifactSource;
};

let cachedArtifacts: EngineArtifacts | null = null;
let cachedBundleId: string | null = null;

export type ResolveEngineArtifactsOptions = {
  wasmPath?: string;
  runtimeBundle?: ResolvedRuntimeBundle;
  /** OBS-3DD — when false, legacy UAEC discovery is forbidden. */
  allowArtifactDiscovery?: boolean;
};

function isResolvedFilesystemPath(location: string): boolean {
  if (typeof process === "undefined" || !process.versions?.node) {
    return false;
  }
  if (/^https?:\/\//i.test(location)) {
    return false;
  }
  if (location.startsWith("/assets/") || location.startsWith("@/")) {
    return false;
  }
  return true;
}

async function loadNodeFsPromises(): Promise<{
  readFile: (path: string, options?: BufferEncoding | null) => Promise<string | Buffer>;
}> {
  // Node-only path used by desktop/test hosts. Construct the require dynamically
  // so Metro/Expo mobile bundling does not try to resolve `node:fs/promises`.
  if (typeof process === "undefined" || !process.versions?.node) {
    throw new Error("[Aevara] filesystem artifact paths require a Node host");
  }
  const req = (0, eval)("require") as NodeRequire;
  return req("fs/promises") as {
    readFile: (path: string, options?: BufferEncoding | null) => Promise<string | Buffer>;
  };
}

async function loadBytesAtResolvedPath(location: string): Promise<ArrayBuffer> {
  if (isResolvedFilesystemPath(location)) {
    return loadWasmFromNodePath(location);
  }

  try {
    const { isExpoRuntimeBundleLocation, readExpoResolvedLocationBytes } = await import(
      "@/runtime/bootstrap/ExpoAssetBundleTransport"
    );
    if (isExpoRuntimeBundleLocation(location)) {
      const bytes = await readExpoResolvedLocationBytes(location);
      return bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength);
    }
  } catch {
    // Non-Expo hosts continue with fetch.
  }

  const url =
    location.startsWith("/") && typeof window !== "undefined" && window.location?.href
      ? new URL(location, window.location.href).href
      : location;

  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`[Aevara] runtime bundle artifact missing at ${location} (${response.status})`);
  }
  return response.arrayBuffer();
}

async function loadTextAtResolvedPath(location: string): Promise<string> {
  if (isResolvedFilesystemPath(location)) {
    const fs = await loadNodeFsPromises();
    const text = await fs.readFile(location, "utf8");
    return typeof text === "string" ? text : Buffer.from(text).toString("utf8");
  }

  try {
    const { isExpoRuntimeBundleLocation, readExpoResolvedLocationText } = await import(
      "@/runtime/bootstrap/ExpoAssetBundleTransport"
    );
    if (isExpoRuntimeBundleLocation(location)) {
      return readExpoResolvedLocationText(location);
    }
  } catch {
    // Non-Expo hosts continue with fetch.
  }

  const url =
    location.startsWith("/") && typeof window !== "undefined" && window.location?.href
      ? new URL(location, window.location.href).href
      : location;

  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`[Aevara] runtime bundle artifact missing at ${location} (${response.status})`);
  }
  return response.text();
}

function mapBundleShellToSource(shell: ResolvedShell): EngineArtifactSource {
  switch (shell) {
    case "expo":
      return "expo";
    case "web":
      return "web";
    case "desktop":
      return "tauri";
    case "canonical":
      return "static";
  }
}

async function resolveFromRuntimeBundle(bundle: ResolvedRuntimeBundle): Promise<EngineArtifacts> {
  const { calendar } = bundle.engines;
  const engineWasm = await loadBytesAtResolvedPath(calendar.wasm);
  const manifestText = await loadTextAtResolvedPath(calendar.wasm_manifest);
  const stateText = await loadTextAtResolvedPath(calendar.aevara_state);
  const wasmManifest = JSON.parse(manifestText) as WasmManifest;
  const aevaraState = JSON.parse(stateText) as AevaraState;
  const integrity = await applyArtifactPolicyChecks(
    engineWasm,
    wasmManifest,
    aevaraState,
    undefined,
    manifestText,
    stateText,
  );

  return {
    engineWasm,
    wasmManifest,
    aevaraState,
    integrity,
    source: mapBundleShellToSource(bundle.shell),
  };
}

async function isReleaseArtifactPolicy(): Promise<boolean> {
  if (typeof process !== "undefined" && process.versions?.node && !isWebShell()) {
    return process.env.EXPO_PUBLIC_RUNTIME_MODE === "release";
  }
  const { getRuntimeMode } = await import("@/config/runtimeMode");
  return getRuntimeMode() === "release";
}

function isWebShell(): boolean {
  return typeof window !== "undefined";
}

let cachedPlatformOS: string | null = null;

async function resolvePlatformOS(): Promise<string> {
  if (cachedPlatformOS !== null) {
    return cachedPlatformOS;
  }
  if (typeof process !== "undefined" && process.versions?.node && !isWebShell()) {
    cachedPlatformOS = "web";
    return cachedPlatformOS;
  }
  const { Platform } = (await import("react-native")) as { Platform: { OS: string } };
  cachedPlatformOS = Platform.OS;
  return cachedPlatformOS;
}

function resolveAssetUrl(relativePath: string): string {
  if (isWebShell() && window.location?.href) {
    return new URL(relativePath, window.location.href).href;
  }
  return relativePath;
}

async function labelSource(): Promise<EngineArtifactSource> {
  if ((await resolvePlatformOS()) !== "web") {
    return "expo";
  }
  if (!isWebShell()) {
    return "static";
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

async function sha256HexText(text: string): Promise<string | null> {
  if (typeof TextEncoder === "undefined") {
    return null;
  }
  return sha256HexBuffer(new TextEncoder().encode(text).buffer);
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

async function fetchRequiredText(relativePath: string): Promise<string> {
  const url = resolveAssetUrl(relativePath);
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`[Aevara] UAEC artifact missing at ${relativePath} (${response.status})`);
  }
  return response.text();
}

async function loadWasmFromUaecBundle(): Promise<ArrayBuffer> {
  if ((await resolvePlatformOS()) === "web") {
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

  const { File } = await import("expo-file-system");
  const bytes = await new File(asset.localUri).bytes();
  return bytes.buffer.slice(
    bytes.byteOffset,
    bytes.byteOffset + bytes.byteLength,
  );
}

async function loadWasmFromNodePath(path: string): Promise<ArrayBuffer> {
  const fs = await loadNodeFsPromises();
  const buf = (await fs.readFile(path)) as Buffer;
  return buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.byteLength);
}

async function loadManifestFromUaecBundle(): Promise<WasmManifest> {
  if ((await isReleaseArtifactPolicy()) && (await resolvePlatformOS()) === "web") {
    const text = await fetchRequiredText(UAEC_PATHS.manifest);
    return JSON.parse(text) as WasmManifest;
  }
  return wasmManifestBundled as WasmManifest;
}

async function loadStateFromUaecBundle(): Promise<AevaraState> {
  if ((await isReleaseArtifactPolicy()) && (await resolvePlatformOS()) === "web") {
    const text = await fetchRequiredText(UAEC_PATHS.state);
    return JSON.parse(text) as AevaraState;
  }
  return aevaraStateBundled as AevaraState;
}

async function loadReleaseLock(): Promise<ReleaseLock> {
  const text = await fetchRequiredText(UAEC_PATHS.releaseLock);
  const lock = JSON.parse(text) as ReleaseLock;
  if (lock.schema !== "orae-release-lock/v1") {
    errorArtifact("MANIFEST", `unsupported release lock schema: ${lock.schema}`);
    throw new Error("RELEASE_LOCK_FATAL_INVALID_SCHEMA");
  }
  for (const flag of [
    "exe_embed_matches_frontend_export",
    "frontend_wasm_matches_canonical",
    "manifests_aligned",
  ] as const) {
    if (lock.parity?.[flag] !== true) {
      errorArtifact("MANIFEST", `release lock parity.${flag} is not true`);
      throw new Error("RELEASE_LOCK_FATAL_PARITY");
    }
  }
  return lock;
}

async function applyArtifactPolicyChecks(
  engineWasm: ArrayBuffer,
  wasmManifest: WasmManifest,
  aevaraState: AevaraState,
  releaseLock: ReleaseLock | undefined,
  manifestBytes: string | null,
  stateBytes: string | null,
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
  const liveWasmSha = await sha256HexBuffer(engineWasm);

  if (releaseLock) {
    const expectedWasmSha = releaseLock.wasm.engine_sha256;
    integrity.releaseLockMatch = liveWasmSha === expectedWasmSha;
    if (!integrity.releaseLockMatch) {
      errorArtifact("WASM", "engine.wasm SHA mismatch with release.lock", expectedWasmSha, liveWasmSha ?? undefined);
      throw new Error("WASM_FATAL_RELEASE_LOCK_MISMATCH");
    }

    if (manifestBytes) {
      const manifestSha = await sha256HexText(manifestBytes);
      integrity.manifestShaMatch = manifestSha === releaseLock.wasm.wasmManifest_sha256;
      if (!integrity.manifestShaMatch) {
        errorArtifact(
          "MANIFEST",
          "wasmManifest.json SHA mismatch with release.lock",
          releaseLock.wasm.wasmManifest_sha256,
          manifestSha ?? undefined,
        );
        throw new Error("MANIFEST_FATAL_RELEASE_LOCK_MISMATCH");
      }
    }

    if (stateBytes) {
      const stateSha = await sha256HexText(stateBytes);
      integrity.stateMatch = stateSha === releaseLock.wasm.aevara_state_sha256;
      if (!integrity.stateMatch) {
        errorArtifact(
          "STATE",
          "aevara_state.json SHA mismatch with release.lock",
          releaseLock.wasm.aevara_state_sha256,
          stateSha ?? undefined,
        );
        throw new Error("STATE_FATAL_RELEASE_LOCK_MISMATCH");
      }
    }
  } else {
    const expectedWasmSha = wasmManifest.wasm_engine_sha256;
    if (expectedWasmSha && liveWasmSha) {
      integrity.wasmShaMatch = liveWasmSha === expectedWasmSha;
      if (!integrity.wasmShaMatch) {
        warnArtifact("WASM", "WASM SHA mismatch detected", expectedWasmSha, liveWasmSha);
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

/** Load UAEC contract artifacts (cached). Node tests may pass wasmPath or runtimeBundle override. */
export async function resolveEngineArtifacts(
  options?: ResolveEngineArtifactsOptions,
): Promise<EngineArtifacts> {
  const hasWasmPathOverride = Boolean(options?.wasmPath);
  const bundle = options?.runtimeBundle;
  const policy = getRuntimeExecutionPolicy();
  const allowDiscovery = options?.allowArtifactDiscovery ?? allowsArtifactDiscovery(policy);

  assertCertifiedRuntimeBundle(bundle, { wasmPath: options?.wasmPath });

  if (hasWasmPathOverride && !allowsTestFixtureOverride(policy)) {
    throw new RuntimeDeterminismError(CERTIFIED_FIXTURE_FORBIDDEN_MESSAGE);
  }

  if (cachedArtifacts && !hasWasmPathOverride) {
    if (bundle) {
      if (cachedBundleId === bundle.manifest.bundle_id) {
        return cachedArtifacts;
      }
    } else if (!cachedBundleId) {
      return cachedArtifacts;
    }
  }

  if (bundle && !hasWasmPathOverride) {
    const artifacts = await resolveFromRuntimeBundle(bundle);
    cachedArtifacts = artifacts;
    cachedBundleId = bundle.manifest.bundle_id;
    return artifacts;
  }

  assertArtifactDiscoveryAllowed(allowDiscovery);

  const source = await labelSource();
  const releasePolicy = (await isReleaseArtifactPolicy()) && (await resolvePlatformOS()) === "web";
  const manifestBytes = releasePolicy ? await fetchRequiredText(UAEC_PATHS.manifest) : null;
  const stateBytes = releasePolicy ? await fetchRequiredText(UAEC_PATHS.state) : null;
  const releaseLock = releasePolicy ? await loadReleaseLock() : undefined;

  const engineWasm = options?.wasmPath
    ? await loadWasmFromNodePath(options.wasmPath)
    : await loadWasmFromUaecBundle();
  const wasmManifest = manifestBytes
    ? (JSON.parse(manifestBytes) as WasmManifest)
    : await loadManifestFromUaecBundle();
  const aevaraState = stateBytes
    ? (JSON.parse(stateBytes) as AevaraState)
    : await loadStateFromUaecBundle();
  const integrity = await applyArtifactPolicyChecks(
    engineWasm,
    wasmManifest,
    aevaraState,
    releaseLock,
    manifestBytes,
    stateBytes,
  );

  const artifacts: EngineArtifacts = {
    engineWasm,
    wasmManifest,
    aevaraState,
    releaseLock,
    integrity,
    source,
  };

  if (!hasWasmPathOverride) {
    cachedArtifacts = artifacts;
    cachedBundleId = null;
  }
  return artifacts;
}

export function getCachedEngineArtifacts(): EngineArtifacts | null {
  return cachedArtifacts;
}

export function resetEngineArtifactsCacheForTests(): void {
  cachedArtifacts = null;
  cachedBundleId = null;
  cachedPlatformOS = null;
  resetArtifactPolicyForTests();
}
