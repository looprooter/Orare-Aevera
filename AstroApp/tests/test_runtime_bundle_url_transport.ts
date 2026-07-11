/**
 * OBS-3G2-B.6.2 — URL Runtime Bundle transport equivalence tests.
 * Run: npx tsx tests/test_runtime_bundle_url_transport.ts (from AstroApp/)
 *
 * Proves UrlBundleTransport feeds the same verifier as FilesystemBundleTransport.
 * Temp copies are sanitized to the certified inventory (manifest + provenance) so
 * untracked staging leftovers in the live tree cannot break equivalence proofs.
 */

import fs from "node:fs";
import http from "node:http";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  FilesystemBundleTransport,
  UrlBundleTransport,
  createBundleTransport,
  inventoryFromManifestAndProvenance,
} from "../src/runtime/bootstrap/BundleTransport";
import {
  buildResolvedRuntimeBundle,
  resolveExpoBundleRoot,
  type RuntimeBundleManifest,
} from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  BUNDLE_IDENTITY_MISMATCH,
  RUNTIME_BUNDLE_INTEGRITY_FAILURE,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
import {
  computeBundleManifestWitnessDigest,
  computeBundleManifestWitnessDigestSync,
  verifyRuntimeBundle,
} from "../src/runtime/bootstrap/RuntimeBundleVerifier";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

function copyDirSync(src: string, dest: string): void {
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

function rebindManifestWitness(bundleRoot: string): void {
  const witnessPath = path.join(bundleRoot, "witnesses", "bundle_manifest.sha256");
  const digest = computeBundleManifestWitnessDigestSync(bundleRoot);
  fs.writeFileSync(witnessPath, `${digest}\n`, "utf8");
}

/**
 * Keep only certified members (manifest + provenance inventory).
 * Removes untracked staging leftovers so FS walk ≡ URL inventory.
 */
function sanitizeToCertifiedInventory(bundleRoot: string): string[] {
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
  const removed: string[] = [];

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
          removed.push(rel);
        }
      }
    }
  };
  walk(bundleRoot);
  rebindManifestWitness(bundleRoot);
  return removed;
}

function makeCertifiedTempBundle(): string {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), "orae-url-transport-"));
  copyDirSync(EXPO_BUNDLE_ROOT, tempRoot);
  sanitizeToCertifiedInventory(tempRoot);
  return tempRoot;
}

async function serveBundleRoot(bundleRoot: string): Promise<{
  baseUrl: string;
  close: () => Promise<void>;
  overwrite: (relativePath: string, bytes: Buffer) => void;
}> {
  const overlays = new Map<string, Buffer>();
  const server = http.createServer((req, res) => {
    const urlPath = decodeURIComponent((req.url ?? "/").split("?")[0] ?? "/");
    const rel = urlPath.replace(/^\/+/, "");
    if (overlays.has(rel)) {
      res.writeHead(200);
      res.end(overlays.get(rel));
      return;
    }
    const full = path.join(bundleRoot, ...rel.split("/"));
    if (!full.startsWith(path.resolve(bundleRoot)) || !fs.existsSync(full) || !fs.statSync(full).isFile()) {
      res.writeHead(404);
      res.end("missing");
      return;
    }
    res.writeHead(200);
    res.end(fs.readFileSync(full));
  });

  await new Promise<void>((resolve) => {
    server.listen(0, "127.0.0.1", () => resolve());
  });
  const address = server.address();
  if (!address || typeof address === "string") {
    throw new Error("failed to bind local bundle server");
  }
  return {
    baseUrl: `http://127.0.0.1:${address.port}`,
    overwrite: (relativePath, bytes) => {
      overlays.set(relativePath.replace(/^\/+/, ""), bytes);
    },
    close: () =>
      new Promise<void>((resolve, reject) => {
        server.close((err) => (err ? reject(err) : resolve()));
      }),
  };
}

function loadBundleFromRoot(bundleRoot: string, shell: "expo" | "web", manifest: RuntimeBundleManifest) {
  return buildResolvedRuntimeBundle({ bundleRoot, shell, manifest });
}

function readManifest(bundleRoot: string): RuntimeBundleManifest {
  return JSON.parse(
    fs.readFileSync(path.join(bundleRoot, "manifest.json"), "utf8"),
  ) as RuntimeBundleManifest;
}

async function test_transport_selection(): Promise<void> {
  const fsTx = createBundleTransport(EXPO_BUNDLE_ROOT);
  assert(fsTx.kind === "filesystem", "absolute path must select filesystem transport");

  const urlTx = createBundleTransport("https://tauri.localhost/assets/runtime_bundle");
  assert(urlTx.kind === "url", "https root must select URL transport");

  const assetTx = createBundleTransport("/assets/runtime_bundle");
  assert(assetTx.kind === "url", "/assets/ root must select URL transport");
}

async function test_inventory_equivalence(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const fsList = await new FilesystemBundleTransport(tempRoot).listFiles();
    const urlList = await new UrlBundleTransport(server.baseUrl).listFiles();
    assert(
      JSON.stringify(fsList) === JSON.stringify(urlList),
      `inventory mismatch\nFS-only: ${fsList.filter((f) => !urlList.includes(f)).join(", ")}\nURL-only: ${urlList.filter((f) => !fsList.includes(f)).join(", ")}`,
    );

    const manifest = readManifest(tempRoot);
    const provenance = JSON.parse(
      fs.readFileSync(
        path.join(tempRoot, ...manifest.engines.cosmology.interpreter.witness_ref.split("/")),
        "utf8",
      ),
    ) as { files?: Array<{ name?: string }> };
    const inventory = inventoryFromManifestAndProvenance(manifest, provenance);
    assert(
      JSON.stringify(fsList) === JSON.stringify(inventory),
      "reconstructed inventory must match filesystem walk",
    );
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_witness_equivalence(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const fsTransport = new FilesystemBundleTransport(tempRoot);
    const urlTransport = new UrlBundleTransport(server.baseUrl);
    const fsDigest = await computeBundleManifestWitnessDigest(tempRoot, fsTransport);
    const urlDigest = await computeBundleManifestWitnessDigest(server.baseUrl, urlTransport);
    assert(fsDigest === urlDigest, `FS digest ${fsDigest} !== URL digest ${urlDigest}`);
    assert(fsDigest.length === 64, "sha256 hex length");
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_verification_equivalence(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const manifest = readManifest(tempRoot);
    const fsTransport = new FilesystemBundleTransport(tempRoot);
    const urlTransport = new UrlBundleTransport(server.baseUrl);
    const fsBundle = loadBundleFromRoot(tempRoot, "expo", manifest);
    const urlBundle = loadBundleFromRoot(server.baseUrl, "web", manifest);

    const fsResult = await verifyRuntimeBundle(fsBundle, fsTransport);
    const urlResult = await verifyRuntimeBundle(urlBundle, urlTransport);
    assert(fsResult.valid, `filesystem verify failed: ${JSON.stringify(fsResult)}`);
    assert(urlResult.valid, `URL verify failed: ${JSON.stringify(urlResult)}`);
    if (fsResult.valid && urlResult.valid) {
      assert(
        fsResult.witnessSummary.bundle_manifest_sha256 ===
          urlResult.witnessSummary.bundle_manifest_sha256,
        "witness summary must match",
      );
    }
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_url_tamper_fails_like_filesystem(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const manifestPath = path.join(tempRoot, "manifest.json");
    const original = fs.readFileSync(manifestPath);
    const parsed = JSON.parse(original.toString("utf8")) as Record<string, unknown>;
    parsed.bundle_id = "tampered-via-url";
    const tampered = Buffer.from(`${JSON.stringify(parsed)}\n`, "utf8");

    fs.writeFileSync(manifestPath, tampered);
    const fsManifest = JSON.parse(tampered.toString("utf8")) as RuntimeBundleManifest;
    const fsResult = await verifyRuntimeBundle(
      loadBundleFromRoot(tempRoot, "expo", fsManifest),
      new FilesystemBundleTransport(tempRoot),
    );
    assert(!fsResult.valid, "filesystem tamper must fail");
    assert(
      !fsResult.valid && fsResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
      `expected identity mismatch on FS: ${!fsResult.valid ? fsResult.failures.join(",") : ""}`,
    );

    fs.writeFileSync(manifestPath, original);
    rebindManifestWitness(tempRoot);
    server.overwrite("manifest.json", tampered);

    const urlManifest = JSON.parse(tampered.toString("utf8")) as RuntimeBundleManifest;
    const urlResult = await verifyRuntimeBundle(
      loadBundleFromRoot(server.baseUrl, "web", urlManifest),
      new UrlBundleTransport(server.baseUrl),
    );
    assert(!urlResult.valid, "URL tamper must fail");
    assert(
      !urlResult.valid && urlResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
      `expected identity mismatch on URL: ${!urlResult.valid ? urlResult.failures.join(",") : ""}`,
    );
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function test_url_member_tamper_integrity_failure(): Promise<void> {
  const tempRoot = makeCertifiedTempBundle();
  const server = await serveBundleRoot(tempRoot);
  try {
    const wasmRel = "engines/calendar/engine.wasm";
    const bytes = fs.readFileSync(path.join(tempRoot, ...wasmRel.split("/")));
    const flipped = Buffer.from(bytes);
    flipped[flipped.length - 1] = flipped[flipped.length - 1]! ^ 0xff;
    server.overwrite(wasmRel, flipped);

    const manifest = readManifest(tempRoot);
    const urlResult = await verifyRuntimeBundle(
      loadBundleFromRoot(server.baseUrl, "web", manifest),
      new UrlBundleTransport(server.baseUrl),
    );
    assert(!urlResult.valid, "tampered wasm over URL must fail");
    if (!urlResult.valid) {
      assert(
        urlResult.failures.includes(RUNTIME_BUNDLE_INTEGRITY_FAILURE) ||
          urlResult.failures.includes(BUNDLE_IDENTITY_MISMATCH),
        `expected integrity/identity failure: ${urlResult.failures.join(", ")}`,
      );
    }
  } finally {
    await server.close();
    fs.rmSync(tempRoot, { recursive: true, force: true });
  }
}

async function main(): Promise<void> {
  console.log("OBS-3G2-B.6.2 — URL Runtime Bundle transport...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  const tests: Array<[string, () => Promise<void>]> = [
    ["transport selection FS vs URL", test_transport_selection],
    ["inventory equivalence", test_inventory_equivalence],
    ["witness digest equivalence", test_witness_equivalence],
    ["verification equivalence", test_verification_equivalence],
    ["URL manifest tamper fails like filesystem", test_url_tamper_fails_like_filesystem],
    ["URL member tamper integrity failure", test_url_member_tamper_integrity_failure],
  ];

  for (const [name, fn] of tests) {
    process.stdout.write(`  ${name}... `);
    await fn();
    console.log("OK");
  }

  console.log(`\nAll ${tests.length} OBS-3G2-B.6.2 URL transport tests passed.`);
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
