/**
 * Phase 5C — read-only browser identity attestation collector.
 * Parses Runtime Attestation panel text from an identity page (Expo Metro / static serve).
 *
 * Usage:
 *   node scripts/audit/execution_certification/browser_identity_collect.mjs \
 *     --url http://127.0.0.1:8090/identity \
 *     --out dist/ci/current/_expo_web_attestation.json \
 *     --method browser_identity_page_expo_metro_8090
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");

function parseArgs(argv) {
  const out = {
    url: process.env.IDENTITY_URL ?? "http://127.0.0.1:8090/identity",
    output: path.join(REPO_ROOT, "dist/ci/current/_expo_web_attestation.json"),
    method: "browser_identity_page",
    waitMs: 15000,
  };
  for (let i = 2; i < argv.length; i++) {
    const arg = argv[i];
    if (arg === "--url") out.url = argv[++i];
    else if (arg === "--out") out.output = path.resolve(REPO_ROOT, argv[++i]);
    else if (arg === "--method") out.method = argv[++i];
    else if (arg === "--wait-ms") out.waitMs = Number(argv[++i]);
  }
  return out;
}

function parseAttestationFromText(text) {
  const level = (label) => {
    const re = new RegExp(`${label}\\s+(pass|fail|not_run|ok|unavailable|error|none)`, "i");
    const m = text.match(re);
    return m?.[1]?.toLowerCase() ?? null;
  };

  const artifact = level("L0 Artifact");
  const runtime = level("L1 Runtime");
  const oracle = level("L2 Oracle");
  const calendarNow = text.match(/calendar\.now\s+(ok|unavailable|error)/i)?.[1]?.toLowerCase();
  const calendarAst = text.match(/calendar\.ast\s+(ok|unavailable|error)/i)?.[1]?.toLowerCase();
  const health = text.match(/health\s+(ok|unavailable|error)/i)?.[1]?.toLowerCase();
  const cosmology = text.match(/cosmology\.live\s+(ok|unavailable|error)/i)?.[1]?.toLowerCase();
  const hostDep = text.match(/Host dependency\s+(none|optional|required)/i)?.[1]?.toLowerCase();

  const artifactSource =
    text.match(/artifact source:\s*(\w+)/i)?.[1]?.toLowerCase() ?? "unknown";

  const frontendSha = text.match(/FRONTEND SHA \(EXECUTING\)\s+([a-f0-9]{64})/i)?.[1];

  return {
    levels: {
      artifact: artifact === "pass" ? "pass" : "fail",
      runtime: runtime === "pass" ? "pass" : "fail",
      oracle: oracle === "pass" ? "pass" : "fail",
    },
    capabilities: {
      "calendar.now": calendarNow ?? "error",
      "calendar.ast": calendarAst ?? "error",
      health: health ?? "unavailable",
      "cosmology.live": cosmology ?? "unavailable",
    },
    host_dependency: hostDep ?? "none",
    diagnostics: {
      artifact_source: artifactSource,
      oracle_probe: text.includes("probe: calendar.now") ? "calendar.now" : undefined,
      bundle_sha256_executing: frontendSha,
    },
  };
}

/** Export for tests and CDP collectors that already have page text. */
export function attestationFromIdentityPageText(text, { method, identityUrl } = {}) {
  const parsed = parseAttestationFromText(text);
  return {
    schema: "orae-runtime-attestation/v1",
    timestamp: new Date().toISOString(),
    collection_method: method ?? "browser_identity_page",
    ...parsed,
    diagnostics: {
      ...parsed.diagnostics,
      identity_url: identityUrl,
    },
  };
}

async function main() {
  const args = parseArgs(process.argv);
  console.error(
    `browser_identity_collect: fetch ${args.url} — use CDP/browser automation when fetch cannot execute WASM.\n` +
      "This entrypoint writes attestation JSON when --text-file is provided.",
  );
  const textFileIdx = process.argv.indexOf("--text-file");
  if (textFileIdx === -1) {
    process.exit(2);
  }
  const text = fs.readFileSync(process.argv[textFileIdx + 1], "utf8");
  const attestation = attestationFromIdentityPageText(text, {
    method: args.method,
    identityUrl: args.url,
  });
  fs.mkdirSync(path.dirname(args.output), { recursive: true });
  fs.writeFileSync(args.output, `${JSON.stringify(attestation, null, 2)}\n`, "utf8");
  console.log(JSON.stringify(attestation, null, 2));
}

if (import.meta.url === `file://${process.argv[1].replace(/\\/g, "/")}` ||
    process.argv[1]?.endsWith("browser_identity_collect.mjs")) {
  main().catch((err) => {
    console.error(err instanceof Error ? err.message : String(err));
    process.exit(1);
  });
}
