/**
 * Export per-platform device validation reports for Phase 9 harness.
 * Run: npm run export:device-reports (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import type { AevaranPlatformId } from "../../src/engine/transport/aevaran_engine_transport_interface";
import {
  canonicalEnvelopeHash,
  createNodePlatformTransport,
  defaultWasmPath,
  resetNodeWasmForTests,
} from "../../src/engine/transport/wasmTransportNode";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const VECTORS_PATH = path.join(REPO_ROOT, "tests/device/real_device_test_vectors.json");
const REPORTS_DIR = path.join(REPO_ROOT, "dist/device/reports");
const REGISTRY_PATH = path.join(REPO_ROOT, "contract/update/aevaran_version_registry.json");

const PLATFORMS: AevaranPlatformId[] = ["ios", "android", "desktop", "web"];

async function main(): Promise<void> {
  const wasmPath = defaultWasmPath();
  if (!fs.existsSync(wasmPath)) {
    throw new Error(`missing WASM: ${wasmPath}`);
  }

  const vectors = JSON.parse(fs.readFileSync(VECTORS_PATH, "utf8")) as {
    test_vectors: Array<{ id: string; op: string; params?: Record<string, unknown> }>;
  };

  const registry = JSON.parse(fs.readFileSync(REGISTRY_PATH, "utf8")) as {
    active_release: string;
    releases: Record<string, { wasm_bundle_hash?: string; certificate_hash?: string }>;
  };
  const active = registry.active_release;
  const release = registry.releases[active];

  fs.mkdirSync(REPORTS_DIR, { recursive: true });
  resetNodeWasmForTests();

  for (const platform of PLATFORMS) {
    const transport = createNodePlatformTransport(platform, wasmPath);
    const results = [];

    for (const vector of vectors.test_vectors) {
      const response = await transport.query(vector.op, vector.params ?? {});
      results.push({
        id: vector.id,
        op: vector.op,
        params: vector.params ?? {},
        status: response.envelope.status,
        error: response.envelope.error,
        envelope_hash: canonicalEnvelopeHash(response.raw),
      });
    }

    const report = {
      schema: "orae-device-validation-report/v1",
      platform,
      build_id: `simulated-${platform}-${active}`,
      release_version: active,
      wasm_bundle_hash: release.wasm_bundle_hash,
      certificate_hash: release.certificate_hash,
      captured_at: new Date().toISOString(),
      results,
    };

    const out = path.join(REPORTS_DIR, `${platform}.json`);
    fs.writeFileSync(out, `${JSON.stringify(report, null, 2)}\n`, "utf8");
    console.log(`  wrote ${path.relative(REPO_ROOT, out)}`);

    if (platform === "ios") {
      const reference = { ...report, platform: "reference", build_id: `reference-${active}` };
      const refOut = path.join(REPORTS_DIR, "reference.json");
      fs.writeFileSync(refOut, `${JSON.stringify(reference, null, 2)}\n`, "utf8");
      console.log(`  wrote ${path.relative(REPO_ROOT, refOut)}`);
    }
  }

  console.log("\nDEVICE_REPORTS_EXPORTED");
}

main().catch((error) => {
  console.error("\nDevice report export FAILED:", error);
  process.exit(1);
});
