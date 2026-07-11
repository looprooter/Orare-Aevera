/**
 * OBS-3DB — ResolvedRuntimeBundle TypeScript contract.
 *
 * Mirrors buildlib/runtime_bundle.py resolve_bundle() output (orae-resolved-runtime-bundle/v1).
 * Infrastructure only — no backend or substrate wiring (OBS-3DC+).
 */

import { RuntimeDeterminismError } from "@/runtime/runtimeDeterminismError";

/** Resolved bundle descriptor schema (Python: RESOLVED_BUNDLE_SCHEMA). */
export const RESOLVED_RUNTIME_BUNDLE_SCHEMA = "orae-resolved-runtime-bundle/v1" as const;

/** Embedded runtime bundle manifest schema (Python: RUNTIME_BUNDLE_SCHEMA). */
export const RUNTIME_BUNDLE_MANIFEST_SCHEMA = "orae-runtime-bundle/v1" as const;

export const BUNDLE_MANIFEST_FILENAME = "manifest.json";
export const BUNDLE_WITNESS_FILENAME = "bundle_manifest.sha256";

export type ResolvedShell = "canonical" | "expo" | "web" | "desktop";

/** Relative layout — identical to buildlib/runtime_bundle.py path assembly. */
const LAYOUT = {
  calendarDir: "engines/calendar",
  cosmologyDir: "engines/cosmology",
  pyodideDir: "engines/cosmology/pyodide",
  witnessesDir: "witnesses",
  calendar: {
    wasm: "engine.wasm",
    wasmManifest: "wasmManifest.json",
    aevaraState: "aevara_state.json",
    artifactPack: "artifact_pack.json",
  },
  cosmology: {
    cosmologyBundle: "cosmology_bundle.zip",
  },
  pyodide: {
    js: "pyodide.js",
    wasm: "pyodide.wasm",
    stdlibDir: "stdlib",
    wheelsDir: "wheels",
    provenance: "pyodide_runtime_provenance.json",
  },
} as const;

/** Calendar engine handles — mirrors Python engines.calendar keys. */
export type CalendarEngineHandles = {
  wasm: string;
  wasm_manifest: string;
  aevara_state: string;
  artifact_pack: string;
};

/** Cosmology engine handles — mirrors Python engines.cosmology keys. */
export type CosmologyEngineHandles = {
  pyodide_index_dir: string;
  pyodide_js: string;
  pyodide_wasm: string;
  stdlib_dir: string;
  wheels_dir: string;
  cosmology_bundle: string;
};

/** Runtime bundle manifest (orae-runtime-bundle/v1) — structural subset for typing. */
export type RuntimeBundleManifest = {
  schema: typeof RUNTIME_BUNDLE_MANIFEST_SCHEMA;
  bundle_version: string;
  runtime_version: string;
  bundle_id: string;
  timestamp: string;
  engines: {
    calendar: {
      engine_type: string;
      members: string[];
      file_shas: Record<string, string>;
      scientific_embedded?: string[];
      witness_refs?: {
        freeze_lock?: string;
        uaec_manifest?: string;
      };
      versions?: Record<string, string | undefined>;
    };
    cosmology: {
      engine_type: string;
      interpreter: {
        pyodide_version: string;
        root: string;
        witness_ref: string;
        core_files?: string[];
      };
      scientific_package: {
        name: string;
        sha256: string;
        witness_ref: string;
      };
    };
  };
  scientific_packages: Record<string, unknown>;
  substrates: {
    wasm: { engine: string };
    pyodide: { engine: string };
  };
  witnesses: Record<string, string | undefined>;
  capabilities: Record<string, string[]>;
  integrity: {
    sha_policy: string;
    uaec_member?: boolean;
  };
};

/**
 * Resolved runtime bundle — mirrors Python resolve_bundle() return value.
 *
 * This is not Runtime Public ABI; it is distribution infrastructure passed downward in OBS-3DC+.
 */
export type ResolvedRuntimeBundle = {
  schema: typeof RESOLVED_RUNTIME_BUNDLE_SCHEMA;
  shell: ResolvedShell;
  bundle_root: string;
  manifest_path: string;
  bundle_witness: string;
  engines: {
    calendar: CalendarEngineHandles;
    cosmology: CosmologyEngineHandles;
  };
  manifest: RuntimeBundleManifest;
};

/** Witness file paths resolved from manifest refs (structural; no hash verification). */
export type ResolvedRuntimeBundleWitnessPaths = {
  bundle_manifest_sha256: string;
  uaec_manifest: string;
  pyodide_runtime_provenance: string;
  cosmology_bundle_provenance?: string;
  freeze_lock?: string;
  release_lock?: string;
};

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function requireString(obj: Record<string, unknown>, key: string, label: string): string {
  const value = obj[key];
  if (typeof value !== "string" || value.length === 0) {
    throw new RuntimeDeterminismError(`${label}: missing or invalid string field "${key}"`);
  }
  return value;
}

/** Join bundle_root with relative segments (URL, POSIX web path, or Node filesystem). */
export function joinBundlePath(bundleRoot: string, ...segments: string[]): string {
  const rel = segments.join("/").replace(/^\/+/, "");
  if (/^https?:\/\//i.test(bundleRoot)) {
    const base = bundleRoot.endsWith("/") ? bundleRoot : `${bundleRoot}/`;
    return new URL(rel, base).href;
  }
  if (isNodeFilesystemRoot(bundleRoot)) {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("node:path") as typeof import("node:path");
    return path.resolve(bundleRoot, ...segments);
  }
  const base = bundleRoot.replace(/\/$/, "");
  return `${base}/${rel}`;
}

function isNodeFilesystemRoot(bundleRoot: string): boolean {
  if (typeof process === "undefined" || !process.versions?.node) {
    return false;
  }
  if (/^https?:\/\//i.test(bundleRoot)) {
    return false;
  }
  if (bundleRoot.startsWith("/assets/") || bundleRoot.startsWith("@/")) {
    return false;
  }
  return true;
}

/** Structural validation for orae-runtime-bundle/v1 (no hash verification). */
export function validateRuntimeBundleManifest(manifest: unknown): asserts manifest is RuntimeBundleManifest {
  if (!isRecord(manifest)) {
    throw new RuntimeDeterminismError("runtime bundle manifest must be an object");
  }
  if (manifest.schema !== RUNTIME_BUNDLE_MANIFEST_SCHEMA) {
    throw new RuntimeDeterminismError(
      `runtime bundle manifest schema must be ${RUNTIME_BUNDLE_MANIFEST_SCHEMA}`,
    );
  }
  requireString(manifest, "bundle_version", "manifest");
  requireString(manifest, "runtime_version", "manifest");
  requireString(manifest, "bundle_id", "manifest");
  requireString(manifest, "timestamp", "manifest");

  const engines = manifest.engines;
  if (!isRecord(engines)) {
    throw new RuntimeDeterminismError("manifest.engines required");
  }

  const calendar = engines.calendar;
  if (!isRecord(calendar) || calendar.engine_type !== "wasm") {
    throw new RuntimeDeterminismError("manifest.engines.calendar must be wasm engine");
  }
  if (!Array.isArray(calendar.members) || calendar.members.length === 0) {
    throw new RuntimeDeterminismError("manifest.engines.calendar.members required");
  }
  if (!isRecord(calendar.file_shas)) {
    throw new RuntimeDeterminismError("manifest.engines.calendar.file_shas required");
  }

  const cosmology = engines.cosmology;
  if (!isRecord(cosmology) || cosmology.engine_type !== "pyodide") {
    throw new RuntimeDeterminismError("manifest.engines.cosmology must be pyodide engine");
  }
  const interpreter = cosmology.interpreter;
  if (!isRecord(interpreter)) {
    throw new RuntimeDeterminismError("manifest.engines.cosmology.interpreter required");
  }
  requireString(interpreter, "pyodide_version", "manifest.engines.cosmology.interpreter");
  requireString(interpreter, "root", "manifest.engines.cosmology.interpreter");
  requireString(interpreter, "witness_ref", "manifest.engines.cosmology.interpreter");

  const scientificPackage = cosmology.scientific_package;
  if (!isRecord(scientificPackage)) {
    throw new RuntimeDeterminismError("manifest.engines.cosmology.scientific_package required");
  }
  requireString(scientificPackage, "name", "manifest.engines.cosmology.scientific_package");
  requireString(scientificPackage, "sha256", "manifest.engines.cosmology.scientific_package");
  requireString(scientificPackage, "witness_ref", "manifest.engines.cosmology.scientific_package");

  const substrates = manifest.substrates;
  if (!isRecord(substrates)) {
    throw new RuntimeDeterminismError("manifest.substrates required");
  }
  const wasmSubstrate = substrates.wasm;
  const pyodideSubstrate = substrates.pyodide;
  if (!isRecord(wasmSubstrate) || wasmSubstrate.engine !== "calendar") {
    throw new RuntimeDeterminismError('manifest.substrates.wasm.engine must be "calendar"');
  }
  if (!isRecord(pyodideSubstrate) || pyodideSubstrate.engine !== "cosmology") {
    throw new RuntimeDeterminismError('manifest.substrates.pyodide.engine must be "cosmology"');
  }

  if (!isRecord(manifest.witnesses)) {
    throw new RuntimeDeterminismError("manifest.witnesses required");
  }
  if (!isRecord(manifest.capabilities)) {
    throw new RuntimeDeterminismError("manifest.capabilities required");
  }
  if (!isRecord(manifest.integrity)) {
    throw new RuntimeDeterminismError("manifest.integrity required");
  }
  requireString(manifest.integrity, "sha_policy", "manifest.integrity");
}

/** Structural validation for ResolvedRuntimeBundle (no hash verification). */
export function validateResolvedRuntimeBundle(bundle: unknown): asserts bundle is ResolvedRuntimeBundle {
  if (!isRecord(bundle)) {
    throw new RuntimeDeterminismError("ResolvedRuntimeBundle must be an object");
  }
  if (bundle.schema !== RESOLVED_RUNTIME_BUNDLE_SCHEMA) {
    throw new RuntimeDeterminismError(
      `ResolvedRuntimeBundle.schema must be ${RESOLVED_RUNTIME_BUNDLE_SCHEMA}`,
    );
  }
  const shell = bundle.shell;
  if (shell !== "canonical" && shell !== "expo" && shell !== "web" && shell !== "desktop") {
    throw new RuntimeDeterminismError(`ResolvedRuntimeBundle.shell invalid: ${String(shell)}`);
  }
  requireString(bundle, "bundle_root", "ResolvedRuntimeBundle");
  requireString(bundle, "manifest_path", "ResolvedRuntimeBundle");
  requireString(bundle, "bundle_witness", "ResolvedRuntimeBundle");

  const engines = bundle.engines;
  if (!isRecord(engines)) {
    throw new RuntimeDeterminismError("ResolvedRuntimeBundle.engines required");
  }

  const calendar = engines.calendar;
  if (!isRecord(calendar)) {
    throw new RuntimeDeterminismError("ResolvedRuntimeBundle.engines.calendar required");
  }
  for (const key of ["wasm", "wasm_manifest", "aevara_state", "artifact_pack"] as const) {
    requireString(calendar, key, "ResolvedRuntimeBundle.engines.calendar");
  }

  const cosmology = engines.cosmology;
  if (!isRecord(cosmology)) {
    throw new RuntimeDeterminismError("ResolvedRuntimeBundle.engines.cosmology required");
  }
  for (const key of [
    "pyodide_index_dir",
    "pyodide_js",
    "pyodide_wasm",
    "stdlib_dir",
    "wheels_dir",
    "cosmology_bundle",
  ] as const) {
    requireString(cosmology, key, "ResolvedRuntimeBundle.engines.cosmology");
  }

  validateRuntimeBundleManifest(bundle.manifest);
}

async function readTextAtBundleLocation(location: string): Promise<string> {
  if (isNodeFilesystemRoot(location) || (typeof process !== "undefined" && process.versions?.node && !location.startsWith("http"))) {
    try {
      const fs = await import("node:fs/promises");
      return fs.readFile(location, "utf8");
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      throw new RuntimeDeterminismError(`failed to read bundle file ${location}: ${message}`);
    }
  }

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
      `failed to load bundle resource ${location} (${response.status})`,
    );
  }
  return response.text();
}

/** Load and parse manifest.json from a bundle root. */
export async function loadRuntimeBundleManifest(bundleRoot: string): Promise<RuntimeBundleManifest> {
  const manifestPath = joinBundlePath(bundleRoot, BUNDLE_MANIFEST_FILENAME);
  const text = await readTextAtBundleLocation(manifestPath);
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error);
    throw new RuntimeDeterminismError(`invalid manifest JSON at ${manifestPath}: ${message}`);
  }
  validateRuntimeBundleManifest(parsed);
  return parsed;
}

/**
 * Build ResolvedRuntimeBundle from bundle root + manifest — mirrors Python resolve_bundle().
 */
export function buildResolvedRuntimeBundle(input: {
  bundleRoot: string;
  shell: ResolvedShell;
  manifest: RuntimeBundleManifest;
}): ResolvedRuntimeBundle {
  const { bundleRoot, shell, manifest } = input;
  const calendarBase = joinBundlePath(bundleRoot, LAYOUT.calendarDir);
  const cosmologyBase = joinBundlePath(bundleRoot, LAYOUT.cosmologyDir);
  const pyodideBase = joinBundlePath(bundleRoot, LAYOUT.pyodideDir);

  const resolved: ResolvedRuntimeBundle = {
    schema: RESOLVED_RUNTIME_BUNDLE_SCHEMA,
    shell,
    bundle_root: bundleRoot,
    manifest_path: joinBundlePath(bundleRoot, BUNDLE_MANIFEST_FILENAME),
    bundle_witness: joinBundlePath(bundleRoot, LAYOUT.witnessesDir, BUNDLE_WITNESS_FILENAME),
    engines: {
      calendar: {
        wasm: joinBundlePath(calendarBase, LAYOUT.calendar.wasm),
        wasm_manifest: joinBundlePath(calendarBase, LAYOUT.calendar.wasmManifest),
        aevara_state: joinBundlePath(calendarBase, LAYOUT.calendar.aevaraState),
        artifact_pack: joinBundlePath(calendarBase, LAYOUT.calendar.artifactPack),
      },
      cosmology: {
        pyodide_index_dir: pyodideBase,
        pyodide_js: joinBundlePath(pyodideBase, LAYOUT.pyodide.js),
        pyodide_wasm: joinBundlePath(pyodideBase, LAYOUT.pyodide.wasm),
        stdlib_dir: joinBundlePath(pyodideBase, LAYOUT.pyodide.stdlibDir),
        wheels_dir: joinBundlePath(pyodideBase, LAYOUT.pyodide.wheelsDir),
        cosmology_bundle: joinBundlePath(cosmologyBase, LAYOUT.cosmology.cosmologyBundle),
      },
    },
    manifest,
  };

  validateResolvedRuntimeBundle(resolved);
  return resolved;
}

/** Load manifest and produce ResolvedRuntimeBundle — sole source of runtime asset locations (OBS-3DB). */
export async function loadResolvedRuntimeBundle(input: {
  bundleRoot: string;
  shell: ResolvedShell;
}): Promise<ResolvedRuntimeBundle> {
  const manifest = await loadRuntimeBundleManifest(input.bundleRoot);
  return buildResolvedRuntimeBundle({
    bundleRoot: input.bundleRoot,
    shell: input.shell,
    manifest,
  });
}

/** Resolve witness file paths from manifest refs (structural paths only; no hash checks). */
export function resolveWitnessPaths(bundle: ResolvedRuntimeBundle): ResolvedRuntimeBundleWitnessPaths {
  validateResolvedRuntimeBundle(bundle);

  const { manifest, bundle_root: root } = bundle;
  const calendarRefs = manifest.engines.calendar.witness_refs ?? {};
  const cosmology = manifest.engines.cosmology;

  const paths: ResolvedRuntimeBundleWitnessPaths = {
    bundle_manifest_sha256: bundle.bundle_witness,
    uaec_manifest: joinBundlePath(
      root,
      calendarRefs.uaec_manifest ?? joinBundlePath(LAYOUT.witnessesDir, "uaec_manifest.json"),
    ),
    pyodide_runtime_provenance: joinBundlePath(
      root,
      cosmology.interpreter.witness_ref,
    ),
  };

  if (cosmology.scientific_package.witness_ref) {
    paths.cosmology_bundle_provenance = joinBundlePath(root, cosmology.scientific_package.witness_ref);
  }
  if (calendarRefs.freeze_lock) {
    paths.freeze_lock = joinBundlePath(root, calendarRefs.freeze_lock);
  }

  const releaseLockRel = `${LAYOUT.witnessesDir}/release.lock.json`;
  paths.release_lock = joinBundlePath(root, releaseLockRel);

  return paths;
}

/** Web static export bundle root (`dist/artifacts/frontend/assets/runtime_bundle/`). */
export function resolveWebBundleRoot(): string {
  if (typeof window !== "undefined" && window.location?.href) {
    return new URL("/assets/runtime_bundle/", window.location.href).href.replace(/\/$/, "");
  }
  return "/assets/runtime_bundle";
}

/**
 * Expo bundle root — staged at AstroApp/assets/runtime_bundle/.
 * On Node (tests/CI), pass repoRoot for absolute filesystem resolution.
 */
export function resolveExpoBundleRoot(options?: { repoRoot?: string }): string {
  if (options?.repoRoot) {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const path = require("node:path") as typeof import("node:path");
    return path.join(options.repoRoot, "AstroApp", "assets", "runtime_bundle");
  }
  return "@/assets/runtime_bundle";
}

/** Desktop (Tauri embedded) bundle root — same URL contract as web export. */
export function resolveDesktopBundleRoot(): string {
  if (typeof window !== "undefined" && window.location?.href) {
    const host = window.location.hostname ?? "";
    if (
      host === "tauri.localhost" ||
      host === "ipc.localhost" ||
      host === "asset.localhost" ||
      typeof (window as Window & { __TAURI__?: unknown }).__TAURI__ !== "undefined"
    ) {
      return new URL("/assets/runtime_bundle/", window.location.href).href.replace(/\/$/, "");
    }
  }
  return "/assets/runtime_bundle";
}

export async function resolveWebBundle(): Promise<ResolvedRuntimeBundle> {
  return loadResolvedRuntimeBundle({ bundleRoot: resolveWebBundleRoot(), shell: "web" });
}

export async function resolveExpoBundle(options?: { repoRoot?: string }): Promise<ResolvedRuntimeBundle> {
  return loadResolvedRuntimeBundle({
    bundleRoot: resolveExpoBundleRoot(options),
    shell: "expo",
  });
}

export async function resolveDesktopBundle(): Promise<ResolvedRuntimeBundle> {
  return loadResolvedRuntimeBundle({
    bundleRoot: resolveDesktopBundleRoot(),
    shell: "desktop",
  });
}
