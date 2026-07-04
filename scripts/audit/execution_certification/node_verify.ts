/**
 * Read-only Node certification probe — does not modify runtime.
 * Invoked by run_aevara_execution_certification.py
 */

process.env.EXPO_PUBLIC_RUNTIME_MODE = "wasm";

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  CAPABILITY_TIER_A,
  CAPABILITY_TIER_B,
  ORACLE_EXECUTION_PROBE,
} from "../../../AstroApp/src/engine/attestation/capabilities";
import {
  executeWasmQuery,
  instantiateWasmEngine,
} from "../../../AstroApp/src/engine/wasmEngineCore";
import { parseContractEnvelope } from "../../../AstroApp/src/shared/contractValidator";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const WASM_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasm/engine.wasm");
const MANIFEST_PATH = path.join(REPO_ROOT, "AstroApp/assets/wasmManifest.json");
const STATE_PATH = path.join(REPO_ROOT, "AstroApp/assets/aevara_state.json");
const UAEC_MANIFEST_PATH = path.join(REPO_ROOT, "dist/artifacts/unified/uaec_manifest.json");

const LEGACY_STRINGS = [
  "installRoot",
  "resolveInstallRoot",
  "assertValidInstallation",
  "install_manifest",
  "emitBootstrapTrace",
];

type CapStatus = "ok" | "unavailable" | "error";

function probeOp(
  instance: Awaited<ReturnType<typeof instantiateWasmEngine>>,
  op: string,
  params: Record<string, unknown>,
): { status: CapStatus; envelope?: ReturnType<typeof parseContractEnvelope>; error?: string } {
  try {
    const raw = executeWasmQuery(instance, JSON.stringify({ op, params }));
    const envelope = parseContractEnvelope(raw);
    if (envelope.status === "ok") {
      return { status: "ok", envelope };
    }
    if (envelope.error === "host engine unavailable") {
      return { status: "unavailable", envelope };
    }
    return { status: "error", envelope, error: envelope.error ?? "unknown" };
  } catch (error) {
    return {
      status: "error",
      error: error instanceof Error ? error.message : String(error),
    };
  }
}

async function main(): Promise<void> {
  const requirements = {
    artifact: {
      uaec_files_present: fs.existsSync(WASM_PATH) && fs.existsSync(MANIFEST_PATH) && fs.existsSync(STATE_PATH),
      wasm_magic: false,
      sha_alignment: false,
      legacy_strings_absent: true,
    },
    runtime: {
      wasm_instantiated: false,
      exports_verified: false,
      memory_initialized: false,
    },
    execution: {
      calendar_now_ok: false,
      valid_envelope: false,
      deterministic_metadata: false,
    },
  };

  const capabilities: Record<string, CapStatus> = {};
  const errors: string[] = [];

  const wasmBytes = fs.readFileSync(WASM_PATH);
  requirements.artifact.wasm_magic =
    wasmBytes.length >= 4 &&
    wasmBytes[0] === 0x00 &&
    wasmBytes[1] === 0x61 &&
    wasmBytes[2] === 0x73 &&
    wasmBytes[3] === 0x6d;

  if (fs.existsSync(UAEC_MANIFEST_PATH)) {
    const manifest = JSON.parse(fs.readFileSync(UAEC_MANIFEST_PATH, "utf8")) as {
      files?: Record<string, string>;
    };
    const crypto = await import("node:crypto");
    const liveSha = crypto.createHash("sha256").update(wasmBytes).digest("hex");
    requirements.artifact.sha_alignment = manifest.files?.["engine.wasm"] === liveSha;
  }

  const frontendBundle = path.join(
    REPO_ROOT,
    "dist/artifacts/frontend/_expo/static/js/web",
  );
  if (fs.existsSync(frontendBundle)) {
    const bundles = fs.readdirSync(frontendBundle).filter((f) => f.startsWith("entry-") && f.endsWith(".js"));
    for (const bundle of bundles) {
      const text = fs.readFileSync(path.join(frontendBundle, bundle), "utf8");
      for (const legacy of LEGACY_STRINGS) {
        if (text.includes(legacy)) {
          requirements.artifact.legacy_strings_absent = false;
          errors.push(`legacy string in bundle: ${legacy}`);
        }
      }
    }
  }

  const buffer = wasmBytes.buffer.slice(wasmBytes.byteOffset, wasmBytes.byteOffset + wasmBytes.byteLength);
  const instance = await instantiateWasmEngine(buffer);
  requirements.runtime.wasm_instantiated = true;
  requirements.runtime.exports_verified =
    typeof instance.engineQuery === "function" &&
    typeof instance.engineQueryOutputPtr === "function";
  requirements.runtime.memory_initialized = instance.memory instanceof WebAssembly.Memory;

  const oracle = probeOp(instance, ORACLE_EXECUTION_PROBE.op, ORACLE_EXECUTION_PROBE.params);
  capabilities[ORACLE_EXECUTION_PROBE.op] = oracle.status;
  if (oracle.envelope?.status === "ok") {
    requirements.execution.calendar_now_ok = true;
    requirements.execution.valid_envelope = true;
    requirements.execution.deterministic_metadata =
      oracle.envelope.metadata.deterministic_flag === true &&
      oracle.envelope.metadata.engine_contract_version === "v1";
  }

  for (const [key, spec] of Object.entries(CAPABILITY_TIER_A)) {
    if (key === ORACLE_EXECUTION_PROBE.op) continue;
    const result = probeOp(instance, spec.op, spec.params);
    capabilities[key] = result.status;
  }

  for (const [key, spec] of Object.entries(CAPABILITY_TIER_B)) {
    const result = probeOp(instance, spec.op, spec.params);
    capabilities[key] = result.status;
  }

  const artifactPass =
    requirements.artifact.uaec_files_present &&
    requirements.artifact.wasm_magic &&
    requirements.artifact.legacy_strings_absent;
  const runtimePass =
    requirements.runtime.wasm_instantiated &&
    requirements.runtime.exports_verified &&
    requirements.runtime.memory_initialized;
  const executionPass =
    requirements.execution.calendar_now_ok &&
    requirements.execution.valid_envelope &&
    requirements.execution.deterministic_metadata;

  const hostBridge = capabilities.health === "ok" || capabilities["cosmology.live"] === "ok";

  console.log(
    JSON.stringify(
      {
        environment: "node",
        artifact: artifactPass ? "pass" : "fail",
        runtime: runtimePass ? "pass" : "fail",
        execution: executionPass ? "pass" : runtimePass ? "fail" : "not_run",
        capabilities,
        host_dependency: hostBridge ? "optional" : "none",
        requirements,
        errors,
        attestation_collection: {
          method: "independent_verification",
          note: "collectRuntimeAttestation requires react-native host; Node uses aligned independent probes",
        },
      },
      null,
      2,
    ),
  );
}

main().catch((error) => {
  console.error(JSON.stringify({ environment: "node", error: String(error) }));
  process.exit(1);
});
