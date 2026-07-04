/**
 * Phase 5B — read-only Tauri attestation collector via WebView2 CDP.
 * Requires OraeAevara.exe running with WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9222
 */
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const WebSocket = require("../../../AstroApp/node_modules/ws/index.js");

const HERE = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(HERE, "../../..");
const OUTPUT = path.join(REPO_ROOT, "dist/ci/current/_tauri_attestation.json");
const CDP_PORT = Number(process.env.TAURI_CDP_PORT ?? "9222");
const IDENTITY_URL = process.env.TAURI_IDENTITY_URL ?? "http://tauri.localhost/identity";

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function connectCdp(wsUrl) {
  const ws = new WebSocket(wsUrl);
  let seq = 0;
  const pending = new Map();

  ws.on("message", (raw) => {
    const msg = JSON.parse(String(raw));
    if (msg.id && pending.has(msg.id)) {
      pending.get(msg.id).resolve(msg.result);
      pending.delete(msg.id);
    }
  });

  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const id = ++seq;
      pending.set(id, { resolve, reject });
      ws.send(JSON.stringify({ id, method, params }));
    });

  return new Promise((resolve, reject) => {
    ws.once("open", () => resolve({ ws, send }));
    ws.once("error", reject);
  });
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
      artifact_source: text.includes("artifact source: web") ? "web" : "unknown",
      oracle_probe: text.includes("probe: calendar.now") ? "calendar.now" : undefined,
      collection_page_text_sample: text.slice(0, 500),
    },
  };
}

async function main() {
  const targets = await fetch(`http://127.0.0.1:${CDP_PORT}/json/list`).then((r) => r.json());
  if (!targets.length) {
    throw new Error(`No CDP targets on port ${CDP_PORT} — launch Tauri with remote debugging`);
  }

  const { ws, send } = await connectCdp(targets[0].webSocketDebuggerUrl);
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Page.navigate", { url: IDENTITY_URL });
  await sleep(12000);

  const body = await send("Runtime.evaluate", {
    expression: "document.body.innerText",
    returnByValue: true,
  });

  const text = body.result?.value ?? "";
  const parsed = parseAttestationFromText(text);

  const attestation = {
    schema: "orae-runtime-attestation/v1",
    timestamp: new Date().toISOString(),
    collection_method: "tauri_webview_cdp_identity_page",
    ...parsed,
    diagnostics: {
      ...parsed.diagnostics,
      cdp_target_url: targets[0].url,
      identity_url: IDENTITY_URL,
    },
  };

  fs.mkdirSync(path.dirname(OUTPUT), { recursive: true });
  fs.writeFileSync(OUTPUT, `${JSON.stringify(attestation, null, 2)}\n`, "utf8");
  console.log(JSON.stringify(attestation, null, 2));
  ws.close();
}

main().catch((err) => {
  console.error(err instanceof Error ? err.message : String(err));
  process.exit(1);
});
