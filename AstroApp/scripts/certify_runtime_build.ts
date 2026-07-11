/**
 * OBS-3G2-C — Build-pipeline Runtime Bundle certification.
 *
 * Uses certifyRuntimeBundleRoot() only (same API as launcher / bootstrap).
 * Writes dist/runtime_certification/runtime_certification.json (current build only).
 *
 * Does not mutate Runtime Bundle bytes.
 *
 * Usage (from AstroApp/):
 *   npx tsx scripts/certify_runtime_build.ts
 */

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  certifyRuntimeBundleRoot,
  formatRuntimeBundleCertificationReport,
  type RuntimeBundleCertificationReport,
} from "../src/runtime/bootstrap/RuntimeBundleCertification";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ASTRO_APP = path.resolve(HERE, "..");
const REPO_ROOT = path.resolve(ASTRO_APP, "..");
const CERT_DIR = path.join(REPO_ROOT, "dist", "runtime_certification");
const CERT_FILE = "runtime_certification.json";

type BuildCertificationArtifact = {
  schema: "orae-runtime-build-certification/v1";
  status: "PASS" | "FAIL";
  timestamp: string;
  runtime_version: string;
  policy: "certified";
  verification_mode: "enforce";
  bundle_id: string;
  witness_digest: string;
  transport: "FILESYSTEM" | "URL" | "MIXED";
  roots: Array<{
    bundleRoot: string;
    shell: string;
    transport: "FILESYSTEM" | "URL";
    status: "PASS" | "FAIL";
    witnessDigest: string;
    failures: string[];
  }>;
};

function candidateRoots(): Array<{ root: string; shell: "canonical" | "expo" | "web" | "desktop" }> {
  return [
    { root: path.join(REPO_ROOT, "dist", "runtime_bundle"), shell: "canonical" },
    { root: path.join(ASTRO_APP, "assets", "runtime_bundle"), shell: "expo" },
    {
      root: path.join(REPO_ROOT, "dist", "artifacts", "frontend", "assets", "runtime_bundle"),
      shell: "web",
    },
    {
      root: path.join(REPO_ROOT, "dist", "artifacts", "desktop", "assets", "runtime_bundle"),
      shell: "desktop",
    },
  ];
}

function readRuntimeVersion(bundleRoot: string): string {
  const manifestPath = path.join(bundleRoot, "manifest.json");
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8")) as {
    runtime_version?: string;
  };
  return manifest.runtime_version ?? "unknown";
}

function writeCertificationAtomically(artifact: BuildCertificationArtifact): void {
  fs.mkdirSync(CERT_DIR, { recursive: true });

  // Current build only — remove prior certification artifacts.
  for (const entry of fs.readdirSync(CERT_DIR)) {
    fs.rmSync(path.join(CERT_DIR, entry), { recursive: true, force: true });
  }

  const target = path.join(CERT_DIR, CERT_FILE);
  const tmp = path.join(
    CERT_DIR,
    `.${CERT_FILE}.${process.pid}.${Date.now()}.tmp`,
  );
  fs.writeFileSync(tmp, `${JSON.stringify(artifact, null, 2)}\n`, "utf8");
  fs.renameSync(tmp, target);
}

async function main(): Promise<void> {
  const existing = candidateRoots().filter(({ root }) =>
    fs.existsSync(path.join(root, "manifest.json")),
  );

  if (existing.length === 0) {
    console.error("Runtime Certification FAIL: no Runtime Bundle roots found.");
    process.exit(1);
  }

  const reports: Array<{
    shell: string;
    report: RuntimeBundleCertificationReport;
  }> = [];

  let ok = true;
  for (const { root, shell } of existing) {
    const report = await certifyRuntimeBundleRoot({
      bundleRoot: root,
      shell,
      mode: "enforce",
      policy: "certified",
    });
    console.log(formatRuntimeBundleCertificationReport(report));
    console.log("");
    reports.push({ shell, report });
    if (report.status !== "PASS") {
      ok = false;
    }
  }

  const primary =
    reports.find((r) => r.shell === "canonical")?.report ??
    reports.find((r) => r.shell === "expo")?.report ??
    reports[0]!.report;

  const transports = new Set(reports.map((r) => r.report.transport));
  const transport =
    transports.size === 1 ? ([...transports][0] as "FILESYSTEM" | "URL") : "MIXED";

  const artifact: BuildCertificationArtifact = {
    schema: "orae-runtime-build-certification/v1",
    status: ok ? "PASS" : "FAIL",
    timestamp: new Date().toISOString(),
    runtime_version: readRuntimeVersion(primary.bundleRoot),
    policy: "certified",
    verification_mode: "enforce",
    bundle_id: primary.bundleId,
    witness_digest: primary.witnessDigest,
    transport,
    roots: reports.map(({ shell, report }) => ({
      bundleRoot: report.bundleRoot,
      shell,
      transport: report.transport,
      status: report.status,
      witnessDigest: report.witnessDigest,
      failures: report.failures,
    })),
  };

  writeCertificationAtomically(artifact);
  console.log(`Runtime certification artifact -> ${path.join(CERT_DIR, CERT_FILE)}`);

  if (!ok) {
    console.error("Runtime Certification FAIL");
    process.exit(1);
  }

  // Prove witness identity across roots when all passed.
  const digests = new Set(
    reports.map((r) => r.report.witnessDigest).filter((d) => d.length > 0),
  );
  if (digests.size > 1) {
    console.error("Runtime Certification FAIL: witness digest mismatch across shell roots.");
    process.exit(1);
  }

  console.log("Runtime Certification PASS");
}

main().catch((error: unknown) => {
  const message = error instanceof Error ? error.message : String(error);
  console.error(`Runtime Certification FAIL: ${message}`);
  process.exit(1);
});
