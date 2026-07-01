/**
 * Device parity — all platform transports must yield identical WASM replay envelopes.
 * Run: npm run test:device-parity (from AstroApp/)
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
const VECTORS_PATH = path.join(REPO_ROOT, "tests/simulation/device_test_vectors.json");

const PLATFORMS: AevaranPlatformId[] = ["ios", "android", "desktop", "web"];

function assert(condition: boolean, message: string): void {
  if (!condition) throw new Error(message);
}

type Vector = { id: string; op: string; params?: Record<string, unknown> };

async function main(): Promise<void> {
  const wasmPath = defaultWasmPath();
  assert(fs.existsSync(wasmPath), `missing WASM: ${wasmPath}`);

  const doc = JSON.parse(fs.readFileSync(VECTORS_PATH, "utf8")) as { test_vectors: Vector[] };
  resetNodeWasmForTests();

  const transports = PLATFORMS.map((p) => createNodePlatformTransport(p, wasmPath));

  console.log("Device parity (iOS = Android = Desktop = Web)...\n");

  for (const vector of doc.test_vectors) {
    const params = vector.params ?? {};
    let referenceHash: string | null = null;
    let referenceStatus: string | null = null;
    let referenceError: string | undefined;

    for (const transport of transports) {
      const response = await transport.query(vector.op, params);
      if (referenceHash === null) {
        referenceHash = response.envelope_hash;
        referenceStatus = response.envelope.status;
        referenceError = response.envelope.error;
      } else {
        assert(
          response.envelope_hash === referenceHash,
          `${vector.id} hash mismatch on ${transport.platform}`,
        );
        assert(
          response.envelope.status === referenceStatus,
          `${vector.id} status mismatch on ${transport.platform}`,
        );
      }
    }

    if (vector.id === "uncertified_t") {
      assert(referenceStatus === "error", `${vector.id} must error`);
      assert(
        referenceError === "UNRESOLVED_CONTRACT_STATE",
        `${vector.id} must be UNRESOLVED_CONTRACT_STATE`,
      );
    }

    console.log(`  ok ${vector.id} (${referenceHash?.slice(0, 12)}…)`);
  }

  // Explicit hash stability check across two platforms for certified t
  const ios = createNodePlatformTransport("ios", wasmPath);
  const web = createNodePlatformTransport("web", wasmPath);
  const certified = await ios.query("cosmology.live", { t: 631152000 });
  const certifiedWeb = await web.query("cosmology.live", { t: 631152000 });
  assert(
    canonicalEnvelopeHash(certified.raw) === canonicalEnvelopeHash(certifiedWeb.raw),
    "certified t envelope must match",
  );

  console.log("\nDEVICE_PARITY_OK");
}

main().catch((error) => {
  console.error("\nDevice parity FAILED:", error);
  process.exit(1);
});
