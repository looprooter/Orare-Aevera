/**
 * R-1 — Expo native Runtime Bundle byte transport.
 *
 * Reads Metro-packaged Runtime Bundle members via expo-asset + expo-file-system.
 * Witness digests use original asset bytes.
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  compareBundleRelativePaths,
  inventoryFromManifestAndProvenance,
  type BundleTransport,
} from "./BundleTransport";
import {
  BUNDLE_MANIFEST_FILENAME,
  type RuntimeBundleManifest,
} from "./ResolvedRuntimeBundle";
import {
  EXPO_RUNTIME_BUNDLE_ASSETS,
  EXPO_RUNTIME_BUNDLE_ROOT,
  listExpoRuntimeBundleAssetRels,
} from "./expoRuntimeBundleAssets";

type PyodideProvenanceRecord = {
  files?: Array<{ name?: string }>;
};

async function readAssetModuleBytes(moduleId: number): Promise<Uint8Array> {
  const { Asset } = await import("expo-asset");
  const asset = Asset.fromModule(moduleId);
  await asset.downloadAsync();
  if (!asset.localUri) {
    throw new RuntimeDeterminismError(
      `Expo asset missing localUri for module ${moduleId}`,
    );
  }

  const { File } = await import("expo-file-system");
  return new File(asset.localUri).bytes();
}

/** Normalize `@/assets/runtime_bundle/...` → relative POSIX path. */
export function expoBundleRelativePath(location: string): string | null {
  const roots = [
    EXPO_RUNTIME_BUNDLE_ROOT,
    "@/assets/runtime_bundle/",
    "/assets/runtime_bundle/",
    "/assets/runtime_bundle",
  ];
  for (const root of roots) {
    if (location === root || location === root.replace(/\/$/, "")) {
      return "";
    }
    const prefix = root.endsWith("/") ? root : `${root}/`;
    if (location.startsWith(prefix)) {
      return location.slice(prefix.length);
    }
  }
  if (Object.prototype.hasOwnProperty.call(EXPO_RUNTIME_BUNDLE_ASSETS, location)) {
    return location;
  }
  return null;
}

export async function readExpoRuntimeBundleBytes(relativePath: string): Promise<Uint8Array> {
  const rel = relativePath.replace(/^\/+/, "");
  const moduleId = EXPO_RUNTIME_BUNDLE_ASSETS[rel];
  if (typeof moduleId !== "number") {
    throw new RuntimeDeterminismError(
      `Runtime Bundle member not packaged for Expo: ${rel}`,
    );
  }
  return readAssetModuleBytes(moduleId);
}

export async function readExpoRuntimeBundleText(relativePath: string): Promise<string> {
  const bytes = await readExpoRuntimeBundleBytes(relativePath);
  return new TextDecoder("utf-8").decode(bytes);
}

export async function readExpoResolvedLocationBytes(location: string): Promise<Uint8Array> {
  const rel = expoBundleRelativePath(location);
  if (rel === null || rel === "") {
    throw new RuntimeDeterminismError(`Not an Expo Runtime Bundle location: ${location}`);
  }
  return readExpoRuntimeBundleBytes(rel);
}

export async function readExpoResolvedLocationText(location: string): Promise<string> {
  const rel = expoBundleRelativePath(location);
  if (rel === null || rel === "") {
    throw new RuntimeDeterminismError(`Not an Expo Runtime Bundle location: ${location}`);
  }
  return readExpoRuntimeBundleText(rel);
}

export function isExpoRuntimeBundleLocation(location: string): boolean {
  const rel = expoBundleRelativePath(location);
  return rel !== null && rel !== "";
}

export class ExpoAssetBundleTransport implements BundleTransport {
  /** Reported as url-kind for diagnostics compatibility; bytes come from Expo assets. */
  readonly kind = "url" as const;
  private cachedList: string[] | null = null;

  constructor(readonly root: string = EXPO_RUNTIME_BUNDLE_ROOT) {}

  async readBytes(relativePath: string): Promise<Uint8Array> {
    return readExpoRuntimeBundleBytes(relativePath);
  }

  async readText(relativePath: string): Promise<string> {
    return readExpoRuntimeBundleText(relativePath);
  }

  async exists(relativePath: string): Promise<boolean> {
    return Object.prototype.hasOwnProperty.call(
      EXPO_RUNTIME_BUNDLE_ASSETS,
      relativePath.replace(/^\/+/, ""),
    );
  }

  async listFiles(): Promise<string[]> {
    if (this.cachedList) {
      return this.cachedList;
    }
    try {
      const manifest = JSON.parse(
        await this.readText(BUNDLE_MANIFEST_FILENAME),
      ) as RuntimeBundleManifest;
      const pyodideRef = manifest.engines.cosmology.interpreter.witness_ref;
      const provenance = JSON.parse(await this.readText(pyodideRef)) as PyodideProvenanceRecord;
      this.cachedList = inventoryFromManifestAndProvenance(manifest, provenance);
      return this.cachedList;
    } catch {
      this.cachedList = listExpoRuntimeBundleAssetRels().sort(compareBundleRelativePaths);
      return this.cachedList;
    }
  }
}
