/**
 * Read-only CI certification snapshot reporter (Phase 4 Step 2).
 * Does NOT fail builds or enforce certification.
 *
 * Run: npx tsx scripts/audit/run_aevara_certification_snapshot.ts
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { spawnSync } from "node:child_process";

import {
  ALL_CERTIFICATION_TARGETS,
  getCertificationStatusForAllTargets,
  getCertificationSummaryForAllTargets,
  logCertificationDiagnostics,
} from "../../AstroApp/src/engine/certification/aevaraCertificationConsumer";
import {
  evaluateRuntimeGate,
  toGatePreview,
} from "../../AstroApp/src/engine/certification/aevaraRuntimeGate";
import type {
  CertificationInput,
  TargetEnvironment,
} from "../../AstroApp/src/engine/certification/aevaraCertificationPolicy";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../..");
const CI_CURRENT = path.join(REPO_ROOT, "dist/ci/current");
const OUTPUT_PATH = path.join(CI_CURRENT, "aevara_certification_snapshot.json");

function loadJson(name: string): Record<string, unknown> | null {
  const filePath = path.join(CI_CURRENT, name);
  if (!fs.existsSync(filePath)) {
    return null;
  }
  return JSON.parse(fs.readFileSync(filePath, "utf8")) as Record<string, unknown>;
}

function attestationJsonToInput(raw: Record<string, unknown>): CertificationInput {
  const levels = (raw.levels ?? {}) as Record<string, string>;
  const capabilities = (raw.capabilities ?? {}) as CertificationInput["capabilities"];
  return {
    levels: {
      artifact: levels.artifact === "pass" ? "pass" : "fail",
      runtime: levels.runtime === "pass" ? "pass" : "fail",
      oracle: levels.oracle === "pass" ? "pass" : "fail",
    },
    capabilities,
  };
}

function runNodeProbeInput(): CertificationInput | null {
  const script = path.join(REPO_ROOT, "scripts/audit/execution_certification/node_verify.ts");
  const proc = spawnSync("npx", ["tsx", script], {
    cwd: path.join(REPO_ROOT, "AstroApp"),
    encoding: "utf8",
    shell: true,
  });
  if (proc.status !== 0 || !proc.stdout) {
    return null;
  }
  const data = JSON.parse(proc.stdout) as {
    artifact: string;
    runtime: string;
    execution: string;
    capabilities: Record<string, string>;
  };
  return {
    levels: {
      artifact: data.artifact === "pass" ? "pass" : "fail",
      runtime: data.runtime === "pass" ? "pass" : "fail",
      oracle: data.execution === "pass" ? "pass" : "fail",
    },
    capabilities: data.capabilities as CertificationInput["capabilities"],
  };
}

function buildSnapshot(): Record<string, unknown> {
  const nodeInput = runNodeProbeInput();
  const expoRaw = loadJson("_expo_web_attestation.json");
  const staticRaw = loadJson("_browser_static_attestation.json");
  const tauriRaw = loadJson("_tauri_attestation.json");

  const evidence: Record<string, CertificationInput | null> = {
    node: nodeInput,
    "expo-web": expoRaw ? attestationJsonToInput(expoRaw) : null,
    static: staticRaw ? attestationJsonToInput(staticRaw) : null,
    tauri: tauriRaw ? attestationJsonToInput(tauriRaw) : null,
  };

  const perTarget: Record<string, unknown> = {};

  for (const target of ALL_CERTIFICATION_TARGETS) {
    const input = evidence[target];
    if (!input) {
      perTarget[target] = {
        collected: false,
        note: "No attestation evidence available for this target in CI snapshot pass",
      };
      continue;
    }
    const status = getCertificationStatusForAllTargets(input)[target];
    const gate = evaluateRuntimeGate(target, status);
    perTarget[target] = {
      collected: true,
      input,
      status,
      summary: getCertificationSummaryForAllTargets(input)[target],
      diagnostics: logCertificationDiagnostics(target, input),
      gatePreview: toGatePreview(gate),
      gate,
    };
  }

  return {
    schema: "orae-certification-snapshot/v1",
    timestamp: new Date().toISOString(),
    mode: "observational",
    gateMode: "simulation-only",
    note: "Read-only snapshot — gate preview is simulation only; does not enforce or fail builds",
    targets: perTarget,
  };
}

function main(): void {
  fs.mkdirSync(CI_CURRENT, { recursive: true });
  const snapshot = buildSnapshot();
  fs.writeFileSync(OUTPUT_PATH, `${JSON.stringify(snapshot, null, 2)}\n`, "utf8");
  console.log(JSON.stringify(snapshot, null, 2));
  console.log(`\nWrote ${path.relative(REPO_ROOT, OUTPUT_PATH)}`);
  process.exit(0);
}

main();
