/**
 * Phase 5K — live WebView CDP probe (read-only, Node WebSocket).
 */
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
const EXE = path.join(ROOT, "dist/desktop-tauri/tauri/OraeAevara.exe");

function sha256File(p) {
  return crypto.createHash("sha256").update(fs.readFileSync(p)).digest("hex");
}

function fetchJson(url) {
  return new Promise((resolve, reject) => {
    http
      .get(url, (res) => {
        let body = "";
        res.on("data", (c) => (body += c));
        res.on("end", () => resolve(JSON.parse(body)));
      })
      .on("error", reject);
  });
}

function cdpEvaluate(wsUrl, expression) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    const messages = [];
    let step = 0;
    ws.addEventListener("open", () => {
      ws.send(JSON.stringify({ id: 1, method: "Runtime.enable" }));
    });
    ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(String(ev.data));
      messages.push(msg);
      if (step === 0 && msg.id === 1) {
        step = 1;
        ws.send(
          JSON.stringify({
            id: 2,
            method: "Runtime.evaluate",
            params: { expression, awaitPromise: true, returnByValue: true },
          }),
        );
      } else if (msg.id === 2) {
        ws.close();
        resolve({ msg, messages });
      }
    });
    ws.addEventListener("error", reject);
    setTimeout(() => reject(new Error("CDP timeout")), 30000);
  });
}

const PROBE_JS = String.raw`
(async () => {
  const href = location.href;
  const origin = location.origin;
  const scripts = [...document.scripts].map((s) => s.src).filter(Boolean);
  const resources = performance
    .getEntriesByType("resource")
    .map((r) => r.name)
    .filter((u) => /wasm|entry-|wasmManifest|aevara_state|index\.html/i.test(u));
  const wasmUrl = new URL("/assets/wasm/engine.wasm", location.href).href;
  const wasmResp = await fetch(wasmUrl, { cache: "no-store" });
  const wasmBytes = await wasmResp.arrayBuffer();
  const wasmShaBuf = await crypto.subtle.digest("SHA-256", wasmBytes);
  const wasmSha256 = [...new Uint8Array(wasmShaBuf)].map((b) => b.toString(16).padStart(2, "0")).join("");
  const utcMs = Date.now();
  const imports = {
    orae_host: {
      orae_host_utc_unix_ms: () => utcMs,
      orae_host_engine_query: () => 0,
    },
  };
  const { instance } = await WebAssembly.instantiate(wasmBytes, imports);
  const mem = instance.exports.memory;
  const eq = instance.exports.engine_query;
  const outPtrFn = instance.exports.engine_query_output_ptr;
  const enc = new TextEncoder();
  const off = 1024;
  const run = (payload) => {
    const bytes = enc.encode(payload);
    while (mem.buffer.byteLength < off + bytes.length) {
      mem.grow(Math.max(1, Math.ceil((off + bytes.length - mem.buffer.byteLength) / 65536)));
    }
    new Uint8Array(mem.buffer).set(bytes, off);
    const n = eq(off, bytes.length);
    const outPtr = outPtrFn();
    const view = new Uint8Array(mem.buffer);
    return JSON.parse(new TextDecoder().decode(view.slice(outPtr, outPtr + n)));
  };
  const calendarNow = run(JSON.stringify({ op: "calendar.now", params: {} }));
  const t = calendarNow.result?.mayan_atomic_s;
  const calendarAst = run(JSON.stringify({ op: "calendar.ast", params: { t } }));
  const wasmManifest = await (await fetch(new URL("/assets/wasmManifest.json", location.href), { cache: "no-store" })).json();
  const aevaraState = await (await fetch(new URL("/assets/aevara_state.json", location.href), { cache: "no-store" })).json();
  const bundleScript = scripts.find((s) => s.includes("entry-")) || null;
  let bundleMarkers = {};
  if (bundleScript) {
    const txt = await (await fetch(bundleScript, { cache: "force-cache" })).text();
    for (const m of [
      "cosmology_transport_constants:v1",
      "engine_time.rs:v1",
      "queryCosmologyEnvelope",
      "callWasmEngine",
      "orae_host_engine_query",
      "transport_constants",
      "ea38a59114b8de64",
      "9daaee37147d4acc",
    ]) {
      bundleMarkers[m] = txt.includes(m);
    }
  }
  const impliedEpochMs = utcMs - t * 1000;
  return {
    href,
    origin,
    scripts,
    resources,
    wasmUrl,
    wasmStatus: wasmResp.status,
    wasmSize: wasmBytes.byteLength,
    wasmSha256,
    utcMs,
    impliedEpochMs,
    calendarNow,
    calendarAst,
    wasmManifest,
    aevaraState,
    bundleScript,
    bundleMarkers,
  };
})()
`;

const targets = await fetchJson("http://127.0.0.1:9222/json/list");
const page = targets.find((t) => t.type === "page");
if (!page) {
  console.error("No CDP page target — is OraeAevara running with WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS?");
  process.exit(1);
}

const { msg: cdpMsg } = await cdpEvaluate(page.webSocketDebuggerUrl, PROBE_JS);
const live = cdpMsg.result?.result?.value;
const cdpError = cdpMsg.result?.exceptionDetails || cdpMsg.error;

const exeStat = fs.statSync(EXE);
const report = {
  audit: "phase5k_live_runtime_identity",
  timestamp_utc: new Date().toISOString(),
  cdp_page: {
    title: page.title,
    url: page.url,
    faviconUrl: page.faviconUrl,
  },
  executable: {
    path: EXE,
    sha256: sha256File(EXE),
    size: exeStat.size,
    mtime: exeStat.mtime.toISOString(),
    cwd: path.join(ROOT, "dist/desktop-tauri/tauri"),
  },
  tauri_frontendDist_config: "../../dist/artifacts/frontend",
  cdp_error: cdpError ?? null,
  live,
};

if (live?.calendarNow?.result?.mayan_atomic_s != null) {
  const { spawnSync } = await import("node:child_process");
  const py = spawnSync(
    "poetry",
    [
      "run",
      "python",
      "-c",
      `from datetime import datetime, timezone; from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch; now=datetime.now(timezone.utc); print(mayan_seconds_since_epoch(now))`,
    ],
    { cwd: ROOT, encoding: "utf-8" },
  );
  const tCosmology = Number(py.stdout.trim());
  const tLive = Number(live.calendarNow.result.mayan_atomic_s);
  report.cosmology_t = tCosmology;
  report.delta_t = tLive - tCosmology;
}

const outPath = path.join(ROOT, "legacy/scratch/phase5k_live_report.json");
fs.writeFileSync(outPath, JSON.stringify(report, null, 2));
console.log(JSON.stringify(report, null, 2));
