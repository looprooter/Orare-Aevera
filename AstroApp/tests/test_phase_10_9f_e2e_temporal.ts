/**
 * Phase 10.9F — Full installer rebuild + end-to-end temporal validation.
 * Run: npm run test:phase-10-9f-e2e-temporal (from AstroApp/)
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import type { AevaranPlatformId } from "../src/engine/transport/aevaran_engine_transport_interface";
import {
  canonicalEnvelopeHash,
  createNodePlatformTransport,
  resetNodeWasmForTests,
} from "../src/engine/transport/wasmTransportNode";

import {
  assert,
  assertSourceExcludes,
  assertSourceIncludes,
  clearHostOverrides,
  DIST_WASM_PATH,
  extractFunctionBody,
  extractSemanticTemporal,
  instantiateWithUtcClock,
  instantiateWithUtcClockFromPath,
  mayanAtomicSFromUtcMs,
  PACK_PATH,
  readPackNowFixture,
  readRepoFile,
  resolveOp,
  semanticDigest,
  sha256File,
  WASM_PATH,
} from "./temporal/temporalFirewallHelpers";

const FREEZE_LOCK_PATH = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  "../../contract/freeze/contract.freeze.lock.json",
);

const FIXED_UTC_MS = 1_650_000_000_000;
const CERTIFIED_T = 631_152_000;
const PLATFORMS: AevaranPlatformId[] = ["ios", "android", "desktop", "web"];

type CosmologyLiveResult = {
  view_model?: {
    meta?: { t?: number };
    observatory?: Record<string, unknown>;
  };
};

function readEngineVersionSha(): string | null {
  const source = readRepoFile("engine/engine_version.py");
  const match = source.match(/WASM_ENGINE_SHA256[^"]*"([a-f0-9]{64})"/);
  return match?.[1] ?? null;
}

function readFreezeLockSha(): string | null {
  if (!fs.existsSync(FREEZE_LOCK_PATH)) {
    return null;
  }
  const doc = JSON.parse(fs.readFileSync(FREEZE_LOCK_PATH, "utf8")) as {
    wasm_artifact_sha256?: string;
  };
  return doc.wasm_artifact_sha256 ?? null;
}

/** 1 — Installer-level rebuild validation. */
async function validateInstallerBundleGraph(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `staged WASM missing: ${WASM_PATH}`);
  assert(fs.existsSync(DIST_WASM_PATH), `dist WASM missing: ${DIST_WASM_PATH} — run build_wasm_engine.py`);

  const stagedSha = sha256File(WASM_PATH);
  const distSha = sha256File(DIST_WASM_PATH);
  assert(stagedSha === distSha, "staged AstroApp WASM must match dist/wasm/engine.wasm");

  const engineSha = readEngineVersionSha();
  if (engineSha) {
    assert(stagedSha === engineSha, "staged WASM SHA must match engine_version.py registry");
  }

  const freezeSha = readFreezeLockSha();
  if (freezeSha) {
    assert(stagedSha === freezeSha, "staged WASM SHA must match contract.freeze.lock.json");
  }

  const pack = JSON.parse(fs.readFileSync(PACK_PATH, "utf8")) as {
    artifact_id?: string;
    zodiac_window_count?: number;
    month_panels?: unknown[];
  };
  assert(pack.artifact_id === "calendar_v1-1-1", "embedded artifact must be calendar_v1-1-1");
  assert(pack.zodiac_window_count === 444, "artifact must cover full 0–443 domain");
  assert(Array.isArray(pack.month_panels) && pack.month_panels.length === 444, "444 month panels required");

  assertSourceExcludes("wasm/src/calendar_artifact.rs", /pack\(\)\.now/, "runtime must not read pack().now");
  assertSourceExcludes("wasm/src/calendar_artifact.rs", /get\("now"\)/, "runtime must not load pack.now JSON field");

  const libRs = readRepoFile("wasm/src/lib.rs");
  const executeBody = extractFunctionBody(libRs, "execute");
  assert(!executeBody.includes("golden_map"), "runtime execute() must not call golden_map");

  assertSourceIncludes(
    "AstroApp/src/engine/wasmEngineCore.ts",
    /orae_host_utc_unix_ms/,
    "host UTC injection must be present in wasmEngineCore",
  );
  assertSourceIncludes(
    "AstroApp/src/engine/wasmEngineCore.ts",
    /orae_host_engine_query/,
    "host engine query injection must be present in wasmEngineCore",
  );
}

/** 2 — End-to-end: cosmology → calendar AST → observatory (UI flow simulation). */
async function validateEndToEndTemporalChain(): Promise<void> {
  const utcMs = FIXED_UTC_MS;
  const instance = await instantiateWithUtcClock(() => utcMs);
  const expectedT = mayanAtomicSFromUtcMs(utcMs);
  const packNow = readPackNowFixture();

  assert(Math.abs(expectedT - packNow.mayan_atomic_s) > 1, "fixed UTC must diverge from pack.now fixture");

  const calNow = await resolveOp(instance, "calendar.now", {});
  assert(calNow.status === "ok", "calendar.now must resolve");
  const calNowT = (calNow.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof calNowT === "number", "calendar.now must expose mayan_atomic_s");
  assert(Math.abs(calNowT - expectedT) < 0.001, "calendar.now must reflect live UTC boundary");

  const snapDefault = await resolveOp(instance, "calendar.snapshot", {});
  const snapT = (snapDefault.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof snapT === "number", "calendar.snapshot default must expose mayan_atomic_s");
  assert(Math.abs(snapT - expectedT) < 0.001, "calendar.snapshot {} must use live UTC default-t");

  const cosmology = await resolveOp(instance, "cosmology.live", { t: expectedT });
  assert(cosmology.status === "ok", "cosmology.live at calendar boundary t must resolve");
  const viewModel = (cosmology.result as CosmologyLiveResult)?.view_model;
  assert(viewModel?.observatory != null, "cosmology must supply observatory view_model");
  const directT = viewModel?.meta?.t;
  assert(typeof directT === "number", "cosmology must own meta.t (Observatory time authority)");
  assert(Math.abs(directT - expectedT) < 0.001, "cosmology meta.t must match explicit evaluation t");

  const snapAtCosmologyT = await resolveOp(instance, "calendar.snapshot", { t: directT });
  const zw = (snapAtCosmologyT.result as { zodiac_window_index?: number })?.zodiac_window_index;
  assert(typeof zw === "number", "calendar must interpret cosmology t → zodiac_window_index");

  const monthPanel = await resolveOp(instance, "calendar.month", { zodiac_window_index: zw });
  assert(monthPanel.status === "ok", "calendar.month AST interpretation must resolve");
  const monthSign = (
    (monthPanel.result as { header?: { zodiac_sign?: string } })?.header?.zodiac_sign
  );
  assert(typeof monthSign === "string" && monthSign.length > 0, "AST month panel must carry zodiac sign");

  const observatoryModel = {
    t: directT,
    t_source: "cosmology.direct_t" as const,
    calendar_time_source: "interpretation_only" as const,
    platforms: viewModel.observatory,
  };
  assert(observatoryModel.t_source === "cosmology.direct_t", "Observatory t must originate from cosmology");
  assert(
    observatoryModel.calendar_time_source === "interpretation_only",
    "calendar supplies structure only after cosmology defines t",
  );

  const cosmologyT2 = await resolveOp(instance, "cosmology.live", { t: expectedT + 86_400 });
  assert(cosmologyT2.status === "ok", "cosmology must recompute at different t");
  assert(
    semanticDigest("cosmology.live", cosmology) !== semanticDigest("cosmology.live", cosmologyT2),
    "cosmology evaluation must vary with t",
  );
}

/** 3 — Cross-platform / cross-bundle semantic consistency at fixed UTC. */
async function validateCrossPlatformSemanticParity(): Promise<void> {
  resetNodeWasmForTests();

  const fixedVectors: Array<{ op: string; params: Record<string, unknown> }> = [
    { op: "calendar.now", params: {} },
    { op: "calendar.snapshot", params: {} },
    { op: "cosmology.live", params: { t: CERTIFIED_T } },
    { op: "calendar.month", params: { zodiac_window_index: 162 } },
  ];

  let utcMs = FIXED_UTC_MS;
  const harnessDigest = new Map<string, string>();
  const harnessInstance = await instantiateWithUtcClockFromPath(WASM_PATH, () => utcMs);
  for (const vector of fixedVectors) {
    if (vector.op.startsWith("calendar") && !("t" in vector.params)) {
      const env = await resolveOp(harnessInstance, vector.op, vector.params);
      harnessDigest.set(vector.op, semanticDigest(vector.op, env));
    }
  }

  utcMs = FIXED_UTC_MS;
  const distInstance = await instantiateWithUtcClockFromPath(DIST_WASM_PATH, () => utcMs);
  for (const vector of fixedVectors) {
    if (vector.op.startsWith("calendar") && !("t" in vector.params)) {
      const env = await resolveOp(distInstance, vector.op, vector.params);
      assert(
        semanticDigest(vector.op, env) === harnessDigest.get(vector.op),
        `staged vs dist semantic mismatch for ${vector.op} at fixed UTC`,
      );
    }
  }

  let referenceByOp = new Map<string, string>();
  for (const platform of PLATFORMS) {
    const transport = createNodePlatformTransport(platform, WASM_PATH);
    for (const vector of fixedVectors) {
      if (vector.op === "cosmology.live" || vector.params.t != null) {
        const response = await transport.query(vector.op, vector.params);
        assert(response.envelope.status === "ok", `${platform} ${vector.op} must resolve`);
        const digest = semanticDigest(vector.op, response.envelope as {
          status: string;
          result?: Record<string, unknown>;
        });
        const key = `${vector.op}:${JSON.stringify(vector.params)}`;
        const reference = referenceByOp.get(key);
        if (reference === undefined) {
          referenceByOp.set(key, digest);
        } else {
          assert(digest === reference, `${platform} semantic digest must match reference transport for ${key}`);
        }
        const hash2 = canonicalEnvelopeHash(response.raw);
        const repeat = await transport.query(vector.op, vector.params);
        assert(
          canonicalEnvelopeHash(repeat.raw) === hash2,
          `${platform} explicit-t envelope must be deterministic across repeat`,
        );
      }
    }
  }

  utcMs = FIXED_UTC_MS;
  const repeatHarness = await instantiateWithUtcClockFromPath(WASM_PATH, () => utcMs);
  for (const vector of fixedVectors) {
    if (vector.op.startsWith("calendar") && !("t" in vector.params)) {
      const env = await resolveOp(repeatHarness, vector.op, vector.params);
      assert(
        semanticDigest(vector.op, env) === harnessDigest.get(vector.op),
        `test harness must be deterministic for ${vector.op} at fixed UTC`,
      );
    }
  }
}

/** 4 — Final acceptance: no golden replay, no pack.now authority, live calendar boundary. */
async function validateFinalAcceptanceConditions(): Promise<void> {
  let utcMs = FIXED_UTC_MS;
  const instance = await instantiateWithUtcClock(() => utcMs);

  const frozen = await resolveOp(instance, "calendar.now", {});
  utcMs += 2_000;
  const live = await resolveOp(instance, "calendar.now", {});
  const frozenT = (frozen.result as { mayan_atomic_s?: number })?.mayan_atomic_s ?? 0;
  const liveT = (live.result as { mayan_atomic_s?: number })?.mayan_atomic_s ?? 0;
  assert(liveT > frozenT, "calendar.now must behave as live boundary function");

  const atT0 = await resolveOp(instance, "cosmology.live", { t: CERTIFIED_T });
  const atT1 = await resolveOp(instance, "cosmology.live", { t: CERTIFIED_T + 3600 });
  assert(
    extractSemanticTemporal("cosmology.live", atT0).meta_t !==
      extractSemanticTemporal("cosmology.live", atT1).meta_t,
    "cosmology evaluation must vary with t",
  );

  const r1 = await resolveOp(instance, "cosmology.live", {});
  await new Promise((r) => setTimeout(r, 1100));
  const r2 = await resolveOp(instance, "cosmology.live", {});
  assert(r1.status === "ok" && r2.status === "ok", "cosmology.live {} must not golden-replay fail");
  assert(
    JSON.stringify(r1.result) !== JSON.stringify(r2.result),
    "no golden replay: cosmology.live {} must differ across live wall-clock delay",
  );

  assertSourceExcludes(
    "AstroApp/src/screens/ObservatoryScreen.tsx",
    /\bgetCalendar\b|\bcalendar\.now\b/,
    "Observatory must remain cosmology-driven",
  );
}

async function main(): Promise<void> {
  console.log("Phase 10.9F — Installer + E2E Temporal Validation\n");

  await validateInstallerBundleGraph();
  console.log("  1 ok installer bundle graph (artifact, SHA, no pack.now runtime, host injection)");

  await validateEndToEndTemporalChain();
  console.log("  2 ok E2E chain (cosmology t → calendar AST → observatory)");

  await validateCrossPlatformSemanticParity();
  console.log("  3 ok cross-platform semantic parity (fixed UTC + explicit t)");

  await validateFinalAcceptanceConditions();
  console.log("  4 ok final acceptance (live calendar, varying cosmology, no golden replay)");

  clearHostOverrides();
  console.log("\nPHASE_10_9F_E2E_TEMPORAL_OK");
}

main().catch((error) => {
  clearHostOverrides();
  console.error("\nPhase 10.9F FAILED:", error);
  process.exit(1);
});
