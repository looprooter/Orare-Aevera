/**
 * Shared helpers for Runtime Invariants (Phase 4).
 */

import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { inventoryFromManifestAndProvenance } from "../../src/runtime/bootstrap/BundleTransport";
import {
  resolveExpoBundleRoot,
  type RuntimeBundleManifest,
} from "../../src/runtime/bootstrap/ResolvedRuntimeBundle";
import { computeBundleManifestWitnessDigestSync } from "../../src/runtime/bootstrap/RuntimeBundleVerifier";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const REPO_ROOT = path.resolve(HERE, "../../..");

export function resolveInvariantBundleRoot(): string {
  const expo = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });
  const canonical = path.join(REPO_ROOT, "dist", "runtime_bundle");
  if (fs.existsSync(path.join(expo, "manifest.json"))) {
    return expo;
  }
  if (fs.existsSync(path.join(canonical, "manifest.json"))) {
    return canonical;
  }
  throw new Error(
    "SKIP: no staged Runtime Bundle (AstroApp/assets/runtime_bundle or dist/runtime_bundle)",
  );
}

export function copyDirSync(src: string, dest: string): void {
  fs.mkdirSync(dest, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const srcPath = path.join(src, entry.name);
    const destPath = path.join(dest, entry.name);
    if (entry.isDirectory()) {
      copyDirSync(srcPath, destPath);
    } else {
      fs.copyFileSync(srcPath, destPath);
    }
  }
}

export function rebindManifestWitness(bundleRoot: string): void {
  const witnessPath = path.join(bundleRoot, "witnesses", "bundle_manifest.sha256");
  const digest = computeBundleManifestWitnessDigestSync(bundleRoot);
  fs.writeFileSync(witnessPath, `${digest}\n`, "utf8");
}

/** Keep only certified inventory members so FS walk ≡ URL reconstruction. */
export function sanitizeToCertifiedInventory(bundleRoot: string): void {
  const manifest = JSON.parse(
    fs.readFileSync(path.join(bundleRoot, "manifest.json"), "utf8"),
  ) as RuntimeBundleManifest;
  const provenancePath = path.join(
    bundleRoot,
    ...manifest.engines.cosmology.interpreter.witness_ref.split("/"),
  );
  const provenance = JSON.parse(fs.readFileSync(provenancePath, "utf8")) as {
    files?: Array<{ name?: string }>;
  };
  const allowed = new Set(inventoryFromManifestAndProvenance(manifest, provenance));
  const walk = (dir: string): void => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
        if (fs.readdirSync(full).length === 0) {
          fs.rmdirSync(full);
        }
      } else if (entry.isFile()) {
        const rel = path.relative(bundleRoot, full).split(path.sep).join("/");
        if (!allowed.has(rel)) {
          fs.unlinkSync(full);
        }
      }
    }
  };
  walk(bundleRoot);
  rebindManifestWitness(bundleRoot);
}

export function makeCertifiedTempBundle(): string {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-inv-"));
  copyDirSync(resolveInvariantBundleRoot(), tempRoot);
  sanitizeToCertifiedInventory(tempRoot);
  return tempRoot;
}

export function readText(filePath: string): string {
  return fs.readFileSync(filePath, "utf8");
}

export function startStaticBundleServer(
  root: string,
): Promise<{ port: number; baseUrl: string; close: () => Promise<void> }> {
  return new Promise((resolve, reject) => {
    const server = http.createServer((req, res) => {
      const urlPath = decodeURIComponent((req.url || "/").split("?")[0] || "/");
      const full = path.normalize(path.join(root, urlPath.replace(/^\/+/, "")));
      if (
        !full.startsWith(path.normalize(root)) ||
        !fs.existsSync(full) ||
        fs.statSync(full).isDirectory()
      ) {
        res.writeHead(404);
        res.end("missing");
        return;
      }
      const data = fs.readFileSync(full);
      res.writeHead(200, { "Content-Length": data.length });
      res.end(data);
    });
    server.listen(0, "127.0.0.1", () => {
      const addr = server.address();
      if (!addr || typeof addr === "string") {
        reject(new Error("server bind failed"));
        return;
      }
      resolve({
        port: addr.port,
        baseUrl: `http://127.0.0.1:${addr.port}`,
        close: () => new Promise((res, rej) => server.close((e) => (e ? rej(e) : res()))),
      });
    });
    server.on("error", reject);
  });
}
