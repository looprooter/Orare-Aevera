/**
 * R-2 — Materialize Certified Runtime Bundle Pyodide + host files into app cache
 * so the embedded WebView can load them via file:// URLs.
 *
 * R-3 — Uses modern expo-file-system File/Directory/Paths (no legacy API).
 */

import { Directory, File, Paths } from "expo-file-system";

export type MaterializedPyodideHostPaths = {
  /** Trailing-slash file URI for Pyodide indexURL */
  indexURL: string;
  /** file URI to cosmology_bundle.zip */
  cosmologyBundleURL: string;
  /** file URI to host.html */
  hostHtmlURL: string;
  cacheRoot: string;
};

function ensureDirectory(...parts: Array<string | Directory>): Directory {
  const dir = new Directory(...parts);
  dir.create({ intermediates: true, idempotent: true });
  return dir;
}

function writeBytes(dir: Directory, name: string, bytes: Uint8Array): File {
  const file = new File(dir, name);
  if (!file.exists) {
    file.create({ overwrite: true });
  }
  file.write(bytes);
  return file;
}

function writeText(dir: Directory, name: string, text: string): File {
  const file = new File(dir, name);
  if (!file.exists) {
    file.create({ overwrite: true });
  }
  file.write(text);
  return file;
}

function withTrailingSlash(uri: string): string {
  return uri.endsWith("/") ? uri : `${uri}/`;
}

export async function materializePyodideHostAssets(): Promise<MaterializedPyodideHostPaths> {
  const { readExpoRuntimeBundleBytes } = await import(
    "@/runtime/bootstrap/ExpoAssetBundleTransport"
  );

  const root = ensureDirectory(Paths.cache, "orae_runtime_bundle");
  const pyodideDir = ensureDirectory(root, "engines", "cosmology", "pyodide");
  const cosmologyDir = ensureDirectory(root, "engines", "cosmology");
  const hostDir = ensureDirectory(root, "mobile_runtime", "host");

  const coreFiles = [
    "pyodide.js",
    "pyodide.asm.js",
    "pyodide.asm.wasm",
    "python_stdlib.zip",
    "pyodide-lock.json",
  ];

  for (const name of coreFiles) {
    const bytes = await readExpoRuntimeBundleBytes(
      `engines/cosmology/pyodide/${name}`,
    );
    writeBytes(pyodideDir, name, bytes);
  }

  const zipBytes = await readExpoRuntimeBundleBytes(
    "engines/cosmology/cosmology_bundle.zip",
  );
  const cosmologyZip = writeBytes(cosmologyDir, "cosmology_bundle.zip", zipBytes);

  // Host HTML/JS are app sources — read via Metro assets.
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const hostHtmlModule = require("../../mobile_runtime/host/host.html");
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const hostJsModule = require("../../mobile_runtime/host/host.js");

  const { Asset } = await import("expo-asset");
  const htmlAsset = Asset.fromModule(hostHtmlModule as number);
  const jsAsset = Asset.fromModule(hostJsModule as number);
  await Promise.all([htmlAsset.downloadAsync(), jsAsset.downloadAsync()]);

  if (!htmlAsset.localUri || !jsAsset.localUri) {
    throw new Error("Failed to resolve host.html / host.js assets");
  }

  const htmlBytes = await new File(htmlAsset.localUri).bytes();
  const jsBytes = await new File(jsAsset.localUri).bytes();
  const hostJs = writeBytes(hostDir, "host.js", jsBytes);

  const htmlText = new TextDecoder("utf-8")
    .decode(htmlBytes)
    .replace('src="./host.js"', `src="${hostJs.uri}"`);
  const hostHtml = writeText(hostDir, "host.html", htmlText);

  return {
    indexURL: withTrailingSlash(pyodideDir.uri),
    cosmologyBundleURL: cosmologyZip.uri,
    hostHtmlURL: hostHtml.uri,
    cacheRoot: root.uri,
  };
}
