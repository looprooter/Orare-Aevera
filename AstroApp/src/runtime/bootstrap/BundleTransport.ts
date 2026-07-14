/**
 * OBS-3G2-B.6.1 / B.6.2 — Bundle byte transport (internal).
 *
 * Separates byte acquisition from Runtime Bundle witness verification.
 * Certification is over content; storage medium is irrelevant.
 *
 * B.6.1: FilesystemBundleTransport
 * B.6.2: UrlBundleTransport (manifest + provenance inventory; fetch bytes)
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

import {
  BUNDLE_MANIFEST_FILENAME,
  joinBundlePath,
  type RuntimeBundleManifest,
} from "./ResolvedRuntimeBundle";

export type BundleTransportKind = "filesystem" | "url";

/** Internal transport — obtain bytes for a resolved bundle root. */
export type BundleTransport = {
  readonly kind: BundleTransportKind;
  readonly root: string;
  readBytes(relativePath: string): Promise<Uint8Array>;
  readText(relativePath: string): Promise<string>;
  exists(relativePath: string): Promise<boolean>;
  /** All relative POSIX paths (including witnesses/bundle_manifest.sha256). */
  listFiles(): Promise<string[]>;
};

function nodeFs(): typeof import("node:fs") {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  return require("node:fs");
}

function nodePath(): typeof import("node:path") {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  return require("node:path");
}

function isUrlRoot(bundleRoot: string): boolean {
  if (/^https?:\/\//i.test(bundleRoot)) {
    return true;
  }
  if (bundleRoot.startsWith("/assets/") || bundleRoot.startsWith("@/")) {
    return true;
  }
  return false;
}

function isNodeFilesystemRoot(bundleRoot: string): boolean {
  if (typeof process === "undefined" || !process.versions?.node) {
    return false;
  }
  return !isUrlRoot(bundleRoot);
}

/** Select transport from bundle root shape. */
export function createBundleTransport(bundleRoot: string): BundleTransport {
  if (isExpoNativeBundleRoot(bundleRoot)) {
    // Lazy require keeps Node-only test hosts free of Expo native deps at load time.
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { ExpoAssetBundleTransport } = require("./ExpoAssetBundleTransport") as typeof import("./ExpoAssetBundleTransport");
    return new ExpoAssetBundleTransport(bundleRoot);
  }
  if (isUrlRoot(bundleRoot)) {
    return new UrlBundleTransport(bundleRoot);
  }
  if (isNodeFilesystemRoot(bundleRoot)) {
    return new FilesystemBundleTransport(bundleRoot);
  }
  // Browser absolute path without scheme — treat as URL-relative asset root.
  return new UrlBundleTransport(bundleRoot);
}

function isExpoNativeBundleRoot(bundleRoot: string): boolean {
  if (!(bundleRoot.startsWith("@/") || bundleRoot.startsWith("/assets/"))) {
    return false;
  }
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { Platform } = require("react-native") as { Platform: { OS: string } };
    return Platform.OS === "android" || Platform.OS === "ios";
  } catch {
    return false;
  }
}

export function isFilesystemBundleRoot(bundleRoot: string): boolean {
  return isNodeFilesystemRoot(bundleRoot);
}

export function isUrlBundleRoot(bundleRoot: string): boolean {
  return isUrlRoot(bundleRoot);
}

/**
 * Witness member order — must match buildlib/runtime_bundle.py bind_witnesses().
 *
 * On Windows, pathlib sorts paths case-insensitively; that equals
 * casefold(relative POSIX path). localeCompare (ICU) diverges (e.g. '_' vs '.').
 */
export function compareBundleRelativePaths(a: string, b: string): number {
  const aKey = a.toLowerCase();
  const bKey = b.toLowerCase();
  if (aKey < bKey) return -1;
  if (aKey > bKey) return 1;
  if (a < b) return -1;
  if (a > b) return 1;
  return 0;
}

function walkFilesystemFiles(bundleRoot: string): string[] {
  const fs = nodeFs();
  const path = nodePath();
  const files: string[] = [];
  const walk = (dir: string): void => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
      } else if (entry.isFile()) {
        files.push(path.relative(bundleRoot, full).split(path.sep).join("/"));
      }
    }
  };
  walk(bundleRoot);
  return files.sort(compareBundleRelativePaths);
}

export class FilesystemBundleTransport implements BundleTransport {
  readonly kind = "filesystem" as const;

  constructor(readonly root: string) {}

  async readBytes(relativePath: string): Promise<Uint8Array> {
    const fs = nodeFs();
    const path = nodePath();
    const full = path.join(this.root, ...relativePath.split("/"));
    return new Uint8Array(fs.readFileSync(full));
  }

  async readText(relativePath: string): Promise<string> {
    const bytes = await this.readBytes(relativePath);
    return new TextDecoder("utf-8").decode(bytes);
  }

  async exists(relativePath: string): Promise<boolean> {
    const fs = nodeFs();
    const path = nodePath();
    const full = path.join(this.root, ...relativePath.split("/"));
    return fs.existsSync(full);
  }

  async listFiles(): Promise<string[]> {
    return walkFilesystemFiles(this.root);
  }
}

type PyodideProvenanceRecord = {
  files?: Array<{ name?: string; sha256?: string }>;
};

/**
 * Reconstruct the complete bundle file inventory from manifest + pyodide provenance.
 * Must match filesystem walk of a well-formed Runtime Bundle (OBS-3G2-B.6).
 */
export function inventoryFromManifestAndProvenance(
  manifest: RuntimeBundleManifest,
  provenance: PyodideProvenanceRecord,
): string[] {
  const files = new Set<string>();
  files.add(BUNDLE_MANIFEST_FILENAME);

  const calendarMembers =
    manifest.engines.calendar.members ?? Object.keys(manifest.engines.calendar.file_shas ?? {});
  for (const member of calendarMembers) {
    files.add(`engines/calendar/${member}`);
  }

  const freeze = manifest.engines.calendar.witness_refs?.freeze_lock;
  if (freeze) {
    files.add(freeze);
  }

  const cosName = manifest.engines.cosmology.scientific_package.name;
  files.add(`engines/cosmology/${cosName}`);

  const uaec =
    manifest.engines.calendar.witness_refs?.uaec_manifest ?? "witnesses/uaec_manifest.json";
  files.add(uaec);

  const cosProv = manifest.engines.cosmology.scientific_package.witness_ref;
  if (cosProv) {
    files.add(cosProv);
  }

  const pyodideRef = manifest.engines.cosmology.interpreter.witness_ref;
  files.add(pyodideRef);
  const slash = pyodideRef.lastIndexOf("/");
  const pyodidePrefix = slash >= 0 ? pyodideRef.slice(0, slash + 1) : "engines/cosmology/pyodide/";
  for (const entry of provenance.files ?? []) {
    if (entry.name) {
      files.add(`${pyodidePrefix}${entry.name}`);
    }
  }

  files.add("witnesses/bundle_manifest.sha256");

  return [...files].sort(compareBundleRelativePaths);
}

export class UrlBundleTransport implements BundleTransport {
  readonly kind = "url" as const;
  private cachedList: string[] | null = null;

  constructor(readonly root: string) {}

  private resolveUrl(relativePath: string): string {
    return joinBundlePath(this.root, relativePath);
  }

  async readBytes(relativePath: string): Promise<Uint8Array> {
    const location = this.resolveUrl(relativePath);
    const url =
      location.startsWith("/") && typeof window !== "undefined" && window.location?.href
        ? new URL(location, window.location.href).href
        : location;

    if (typeof fetch !== "function") {
      throw new RuntimeDeterminismError(`fetch unavailable for bundle location: ${location}`);
    }

    const response = await fetch(url, { cache: "no-store" });
    if (!response.ok) {
      throw new RuntimeDeterminismError(
        `failed to load bundle resource ${relativePath} (${response.status})`,
      );
    }
    return new Uint8Array(await response.arrayBuffer());
  }

  async readText(relativePath: string): Promise<string> {
    const bytes = await this.readBytes(relativePath);
    return new TextDecoder("utf-8").decode(bytes);
  }

  async exists(relativePath: string): Promise<boolean> {
    try {
      await this.readBytes(relativePath);
      return true;
    } catch {
      return false;
    }
  }

  async listFiles(): Promise<string[]> {
    if (this.cachedList) {
      return this.cachedList;
    }
    const manifestText = await this.readText(BUNDLE_MANIFEST_FILENAME);
    const manifest = JSON.parse(manifestText) as RuntimeBundleManifest;
    const pyodideRef = manifest.engines.cosmology.interpreter.witness_ref;
    const provenance = JSON.parse(await this.readText(pyodideRef)) as PyodideProvenanceRecord;
    this.cachedList = inventoryFromManifestAndProvenance(manifest, provenance);
    return this.cachedList;
  }
}
