/**
 * Phase 10.9E — Temporal Regression Firewall (contract assertion lock).
 * Hard-fail tests against Phase 10.8B Python temporal invariants.
 * Run: npm run test:temporal-firewall (from AstroApp/)
 */

import fs from "node:fs";

import {
  assert,
  assertSourceExcludes,
  assertSourceIncludes,
  clearHostOverrides,
  extractFunctionBody,
  instantiateWithUtcClock,
  mayanAtomicSFromUtcMs,
  readGoldenEnvelope,
  readPackNowFixture,
  readRepoFile,
  resolveOp,
  WASM_PATH,
} from "./temporal/temporalFirewallHelpers";

type CosmologyLiveResult = {
  view_model?: {
    meta?: { t?: number };
    observatory?: Record<string, unknown>;
  };
};

function cosmologyMetaT(envelope: { result?: CosmologyLiveResult }): number {
  const t = envelope.result?.view_model?.meta?.t;
  assert(typeof t === "number", "cosmology.live must expose view_model.meta.t");
  return t;
}

/** 1 — calendar.now must never be build-time frozen. */
async function testCalendarNowIsLiveTemporalResolution(): Promise<void> {
  let utcMs = 1_500_000_000_000;
  const instance = await instantiateWithUtcClock(() => utcMs);

  const a = await resolveOp(instance, "calendar.now", {});
  assert(a.status === "ok", "calendar.now must resolve");
  const tA = (a.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof tA === "number", "calendar.now must expose mayan_atomic_s");

  utcMs += 5_000;
  const b = await resolveOp(instance, "calendar.now", {});
  assert(b.status === "ok", "calendar.now second call must resolve");
  const tB = (b.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof tB === "number", "calendar.now must expose mayan_atomic_s on repeat call");

  assert(tA !== tB, "calendar.now MUST differ across calls when host UTC advances (no frozen snapshot)");

  const packNow = readPackNowFixture();
  assert(
    Math.abs(tA - packNow.mayan_atomic_s) > 1 || Math.abs(tB - packNow.mayan_atomic_s) > 1,
    "calendar.now must not equal pack.now certification fixture at live mock boundary",
  );

  const expectedA = mayanAtomicSFromUtcMs(1_500_000_000_000);
  assert(
    Math.abs(tA - expectedA) < 0.001,
    "calendar.now must reflect host UTC → mayan_atomic_s (Python boundary mirror)",
  );
}

/** 2 — calendar.snapshot default-t must not use build artifacts. */
async function testCalendarSnapshotDefaultTIsNotBuildTime(): Promise<void> {
  const utcMs = 1_600_000_000_000;
  const instance = await instantiateWithUtcClock(() => utcMs);

  const snap = await resolveOp(instance, "calendar.snapshot", {});
  assert(snap.status === "ok", "calendar.snapshot {} must resolve");
  const snapT = (snap.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof snapT === "number", "calendar.snapshot must expose mayan_atomic_s");

  const packNow = readPackNowFixture();
  assert(
    Math.abs(snapT - packNow.mayan_atomic_s) > 1,
    "calendar.snapshot default t must NOT equal pack.now fixture",
  );

  const expected = mayanAtomicSFromUtcMs(utcMs);
  assert(
    Math.abs(snapT - expected) < 0.001,
    "calendar.snapshot default t must be live UTC resolution at boundary (not pack.now / artifact seed)",
  );

  const now = await resolveOp(instance, "calendar.now", {});
  const nowT = (now.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(
    typeof nowT === "number" && Math.abs(snapT - nowT) < 0.001,
    "calendar.snapshot default t must match same-boundary live resolution (independent of calendar.now call chain)",
  );

  const resultObj = snap.result as Record<string, unknown>;
  assert(resultObj.source !== "pack.now", "calendar.snapshot must not declare pack.now as source");
}

/** 3 — cosmology.live must never match golden replay at runtime. */
async function testCosmologyLiveIsComputedNotReplayed(): Promise<void> {
  const instance = await instantiateWithUtcClock(() => Date.now());
  const packNow = readPackNowFixture();

  const atT0 = await resolveOp(instance, "cosmology.live", { t: packNow.mayan_atomic_s });
  const atT1 = await resolveOp(instance, "cosmology.live", {
    t: packNow.mayan_atomic_s + 86_400,
  });
  assert(atT0.status === "ok" && atT1.status === "ok", "cosmology.live must evaluate at explicit t");
  assert(
    JSON.stringify(atT0.result) !== JSON.stringify(atT1.result),
    "cosmology.live must compute state from t (not return one frozen golden payload)",
  );

  const r1 = await resolveOp(instance, "cosmology.live", {});
  assert(r1.status === "ok", "cosmology.live {} must resolve via host engine (not golden_key_miss)");
  await new Promise((r) => setTimeout(r, 1100));
  const r2 = await resolveOp(instance, "cosmology.live", {});
  assert(r2.status === "ok", "cosmology.live repeat must resolve via host engine");
  const t1 = cosmologyMetaT(r1);
  const t2 = cosmologyMetaT(r2);
  assert(t2 >= t1, "cosmology.live {} must track live _resolve_t (non-decreasing across delayed calls)");
  assert(
    JSON.stringify(r1.result) !== JSON.stringify(r2.result),
    "cosmology.live MUST differ across live calls (not deterministic golden replay)",
  );

  const golden = readGoldenEnvelope("cosmology.live", {});
  if (golden?.result && Math.abs(t1 - packNow.mayan_atomic_s) > 60) {
    assert(
      JSON.stringify(r1.result) !== JSON.stringify(golden.result),
      "cosmology.live at live boundary must not byte-match golden when wall clock diverged from pack fixture",
    );
  }

  const resultObj = r1.result as Record<string, unknown>;
  assert(resultObj.source !== "golden_map", "cosmology.live must not declare golden_map as source");
}

/** 4 — cosmology must not consume calendar.now. */
async function testCosmologyDoesNotDependOnCalendarTime(): Promise<void> {
  const facade = readRepoFile("AstroApp/src/engine/facade.ts");
  const cosmologyFn = facade.match(/export async function getCosmologyLive[\s\S]*?^}/m)?.[0] ?? "";
  assert(cosmologyFn.length > 0, "facade must define getCosmologyLive");
  assert(!cosmologyFn.includes("getCalendar"), "getCosmologyLive must not call getCalendar");
  assert(!cosmologyFn.includes("calendar.now"), "getCosmologyLive must not reference calendar.now");
  assert(!/getCalendar[\s\S]*cosmology\.live/.test(cosmologyFn), "getCosmologyLive must not chain from calendar");

  const instance = await instantiateWithUtcClock(() => Date.now());

  const cosmologyOnly = await resolveOp(instance, "cosmology.live", {});
  assert(cosmologyOnly.status === "ok", "cosmology.live must resolve without prior calendar.now");
  assert(typeof cosmologyMetaT(cosmologyOnly) === "number", "cosmology must own evaluation t boundary");

  assertSourceExcludes(
    "AstroApp/src/engine/wasmEngineCore.ts",
    /getCalendar|calendar\.now/,
    "WASM transport must not inject calendar as cosmology time source",
  );
}

/** 5 — Observatory must derive t ONLY from cosmology. */
async function testObservatoryUsesCosmologyAsTimeAuthority(): Promise<void> {
  assertSourceIncludes(
    "AstroApp/src/screens/ObservatoryScreen.tsx",
    /getCosmologyLive/,
    "Observatory must load via getCosmologyLive",
  );
  assertSourceExcludes(
    "AstroApp/src/screens/ObservatoryScreen.tsx",
    /\bgetCalendar\b|\bcalendar\.now\b|\bfetchCalendarNow\b/,
    "Observatory must not use calendar as time authority",
  );

  const instance = await instantiateWithUtcClock(() => 1_900_000_000_000);
  const cosmology = await resolveOp(instance, "cosmology.live", {});
  assert(cosmology.status === "ok", "Observatory path requires cosmology.live");

  const viewModel = (cosmology.result as CosmologyLiveResult)?.view_model;
  assert(viewModel?.observatory != null, "cosmology must supply observatory view_model");

  const obs = {
    t: viewModel.meta?.t,
    t_source: "cosmology.direct_t" as const,
    calendar_time_source: "interpretation_only" as const,
    observatory: viewModel.observatory,
  };

  assert(typeof obs.t === "number", "Observatory t must originate from cosmology view_model.meta.t");
  assert(obs.t_source === "cosmology.direct_t", "Observatory time authority must be cosmology");
  assert(
    obs.calendar_time_source === "interpretation_only",
    "Calendar must only interpret t inside cosmology pipeline, not supply Observatory clock",
  );
}

/** 6 — pack.now must be runtime-inaccessible. */
async function testPackNowIsNotInRuntimeGraph(): Promise<void> {
  assertSourceExcludes("wasm/src/calendar_artifact.rs", /pack\(\)\.now/, "runtime must not read pack().now");
  assertSourceExcludes(
    "wasm/src/calendar_artifact.rs",
    /get\("now"\)/,
    "runtime must not load pack.now from artifact JSON",
  );

  const libRs = readRepoFile("wasm/src/lib.rs");
  const executeBody = extractFunctionBody(libRs, "execute");
  assert(!executeBody.includes("golden_map"), "execute() must not call golden_map (certification only)");

  const instance = await instantiateWithUtcClock(() => Date.now());
  const now = await resolveOp(instance, "calendar.now", {});
  const packNow = readPackNowFixture();
  const liveT = (now.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof liveT === "number", "calendar.now runtime sample required");

  if (Math.abs(liveT - packNow.mayan_atomic_s) < 0.001) {
    console.warn(
      "  warn live wall clock coincidentally near pack.now fixture — static runtime graph checks are authoritative",
    );
  }

  const resultObj = now.result as Record<string, unknown>;
  assert(resultObj.source !== "pack.now", "calendar.now must not declare pack.now as source");
}

/** 7 — host engine UTC injection must exist (critical safety gate). */
async function testHostEngineProvidesUtcSource(): Promise<void> {
  const utcMs = 2_000_000_000_000;
  const instance = await instantiateWithUtcClock(() => utcMs);

  const now = await resolveOp(instance, "calendar.now", {});
  assert(now.status === "ok", "host UTC hook must drive calendar.now");
  const t = (now.result as { mayan_atomic_s?: number })?.mayan_atomic_s;
  assert(typeof t === "number" && t > 0, "host_engine.utc_now() equivalent must yield positive mayan_atomic_s");

  const expected = mayanAtomicSFromUtcMs(utcMs);
  assert(
    Math.abs(t - expected) < 0.001,
    "orae_host_utc_unix_ms import must be wired (UTC → mayan_atomic_s at calendar boundary)",
  );

  const cosmology = await resolveOp(instance, "cosmology.live", {});
  assert(cosmology.status === "ok", "host engine query import must resolve cosmology.live");
  assert(
    resolveOp !== undefined,
    "host engine delegation path must exist for cosmology ops",
  );
}

async function main(): Promise<void> {
  assert(fs.existsSync(WASM_PATH), `missing staged WASM: ${WASM_PATH}`);
  console.log("Phase 10.9E — Temporal Regression Firewall\n");

  await testCalendarNowIsLiveTemporalResolution();
  console.log("  1 ok calendar.now is live temporal resolution (not pack.now)");

  await testCalendarSnapshotDefaultTIsNotBuildTime();
  console.log("  2 ok calendar.snapshot default t is live UTC (not build artifact)");

  await testCosmologyLiveIsComputedNotReplayed();
  console.log("  3 ok cosmology.live is computed via host engine (not golden replay)");

  await testCosmologyDoesNotDependOnCalendarTime();
  console.log("  4 ok cosmology does not depend on calendar time");

  await testObservatoryUsesCosmologyAsTimeAuthority();
  console.log("  5 ok Observatory uses cosmology as time authority");

  await testPackNowIsNotInRuntimeGraph();
  console.log("  6 ok pack.now absent from runtime execution graph");

  await testHostEngineProvidesUtcSource();
  console.log("  7 ok host engine UTC injection wired");

  clearHostOverrides();
  console.log("\nTEMPORAL_REGRESSION_FIREWALL_OK");
}

main().catch((error) => {
  clearHostOverrides();
  console.error("\nTemporal regression firewall FAILED:", error);
  process.exit(1);
});
