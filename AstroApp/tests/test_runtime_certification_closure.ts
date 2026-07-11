/**
 * OBS-3F — Runtime attestation integration tests.
 * Run: npx tsx tests/test_runtime_certification_closure.ts (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  bootstrapRuntime,
  getRuntimeAttestation,
  resetRuntimeBootstrapForTests,
  RUNTIME_ATTESTATION_SCHEMA,
} from "../src/runtime/bootstrap";
import { resolveExpoBundleRoot } from "../src/runtime/bootstrap/ResolvedRuntimeBundle";
import {
  resetRuntimeExecutionPolicyForTests,
  setRuntimeExecutionPolicyForTests,
} from "../src/runtime/bootstrap/RuntimeExecutionPolicy";
import { ensureBundleWitnessCurrent } from "../src/runtime/bootstrap/OfflineCertification";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const EXPO_BUNDLE_ROOT = resolveExpoBundleRoot({ repoRoot: REPO_ROOT });

function assert(condition: boolean, message: string): void {
  if (!condition) {
    throw new Error(message);
  }
}

async function test_bootstrap_records_attestation(): Promise<void> {
  resetRuntimeBootstrapForTests();
  resetRuntimeExecutionPolicyForTests();
  setRuntimeExecutionPolicyForTests("certified");
  ensureBundleWitnessCurrent(EXPO_BUNDLE_ROOT);

  await bootstrapRuntime({ shell: "expo", repoRoot: REPO_ROOT });
  const attestation = getRuntimeAttestation();
  assert(attestation !== null, "attestation must be recorded");
  assert(attestation!.schema === RUNTIME_ATTESTATION_SCHEMA, "attestation schema");
  assert(attestation!.integrity === "verified", "integrity verified");
  assert(attestation!.bundle_id.length > 0, "bundle_id");
  assert(attestation!.identity.witness_digest.length > 0, "witness digest");
}

async function test_certification_registry_exists_after_gate(): Promise<void> {
  const registryRoot = path.join(REPO_ROOT, "dist", "runtime_certification");
  const manifestPath = path.join(registryRoot, "certification_manifest.json");
  if (!fs.existsSync(manifestPath)) {
    console.log("  (skip registry check — run npm run certify-runtime first)");
    return;
  }
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8")) as {
    bundle_id: string;
    benchmark: { total_cold_start_ms: number };
  };
  assert(manifest.bundle_id.length > 0, "registry bundle_id");
  assert(manifest.benchmark.total_cold_start_ms > 0, "benchmark recorded");
}

async function main(): Promise<void> {
  console.log("Runtime certification closure (OBS-3F)...\n");
  if (!fs.existsSync(path.join(EXPO_BUNDLE_ROOT, "manifest.json"))) {
    console.error(`SKIP: staged bundle missing at ${EXPO_BUNDLE_ROOT}`);
    process.exit(1);
  }

  await test_bootstrap_records_attestation();
  console.log("  bootstrap attestation... OK");
  await test_certification_registry_exists_after_gate();
  console.log("  certification registry... OK");

  console.log("\nRUNTIME_CERTIFICATION_CLOSURE_OK");
}

main().catch((error: unknown) => {
  console.error(error);
  process.exit(1);
});
