#!/usr/bin/env python3
"""Phase 5K — live WebView CDP probe (read-only forensic)."""
from __future__ import annotations

import asyncio
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import urllib.request

ROOT = Path(__file__).resolve().parents[2]
WS_URL = None


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get_cdp_target() -> str:
    data = json.loads(urllib.request.urlopen("http://127.0.0.1:9222/json/list").read())
    for entry in data:
        if entry.get("type") == "page":
            return entry["webSocketDebuggerUrl"]
    raise RuntimeError("no CDP page target")


PROBE_JS = r"""
(async () => {
  const href = location.href;
  const scripts = [...document.scripts].map(s => s.src).filter(Boolean);
  const resources = performance.getEntriesByType('resource')
    .map(r => r.name)
    .filter(u => /wasm|entry-|wasmManifest|aevara_state|index\.html/i.test(u));
  const wasmUrl = new URL('/assets/wasm/engine.wasm', location.href).href;
  const wasmResp = await fetch(wasmUrl, { cache: 'no-store' });
  const wasmBytes = await wasmResp.arrayBuffer();
  const wasmHashBuf = await crypto.subtle.digest('SHA-256', wasmBytes);
  const wasmSha = [...new Uint8Array(wasmHashBuf)].map(b => b.toString(16).padStart(2,'0')).join('');
  const imports = { orae_host: { orae_host_utc_unix_ms: () => Date.now() } };
  const { instance } = await WebAssembly.instantiate(wasmBytes, imports);
  const mem = instance.exports.memory;
  const eq = instance.exports.engine_query;
  const outPtrFn = instance.exports.engine_query_output_ptr;
  const enc = new TextEncoder();
  const payload = JSON.stringify({ op: 'calendar.now', params: {} });
  const bytes = enc.encode(payload);
  const off = 1024;
  while (mem.buffer.byteLength < off + bytes.length) {
    mem.grow(Math.max(1, Math.ceil((off + bytes.length - mem.buffer.byteLength) / 65536)));
  }
  new Uint8Array(mem.buffer).set(bytes, off);
  const n = eq(off, bytes.length);
  const outPtr = outPtrFn();
  const view = new Uint8Array(mem.buffer);
  const raw = new TextDecoder().decode(view.slice(outPtr, outPtr + n));
  const env = JSON.parse(raw);
  const t = env.result?.mayan_atomic_s;
  const astBytes = enc.encode(JSON.stringify({ op: 'calendar.ast', params: { t } }));
  while (mem.buffer.byteLength < off + astBytes.length) mem.grow(1);
  new Uint8Array(mem.buffer).set(astBytes, off);
  const n2 = eq(off, astBytes.length);
  const raw2 = new TextDecoder().decode(view.slice(outPtrFn(), outPtrFn() + n2));
  const astEnv = JSON.parse(raw2);
  let manifest = null;
  let state = null;
  try {
    manifest = await (await fetch(new URL('/assets/wasmManifest.json', location.href), { cache: 'no-store' })).json();
  } catch (e) {
    manifest = { error: String(e) };
  }
  try {
    state = await (await fetch(new URL('/assets/aevara_state.json', location.href), { cache: 'no-store' })).json();
  } catch (e) {
    state = { error: String(e) };
  }
  let bundleTextSample = '';
  for (const src of scripts) {
    if (src.includes('entry-')) {
      try {
        const txt = await (await fetch(src, { cache: 'force-cache' })).text();
        bundleTextSample = txt.slice(0, 200);
        break;
      } catch (e) {}
    }
  }
  return {
    href,
    origin: location.origin,
    scripts,
    resources,
    wasmUrl,
    wasmStatus: wasmResp.status,
    wasmSize: wasmBytes.byteLength,
    wasmSha256: wasmSha,
    utcMs: Date.now(),
    calendarNow: env,
    calendarAst: astEnv,
    wasmManifest: manifest,
    aevaraState: state,
    bundleScript: scripts.find(s => s.includes('entry-')) || null,
  };
})()
"""


async def cdp_eval(ws_url: str, expr: str) -> dict:
    import websockets

    async with websockets.connect(ws_url, max_size=50 * 1024 * 1024) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.enable"}))
        await ws.recv()
        await ws.send(
            json.dumps(
                {
                    "id": 2,
                    "method": "Runtime.evaluate",
                    "params": {"expression": expr, "awaitPromise": True, "returnByValue": True},
                }
            )
        )
        while True:
            msg = json.loads(await ws.recv())
            if msg.get("id") == 2:
                return msg


def main() -> int:
    proc = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            "Get-Process -Name OraeAevara -ErrorAction SilentlyContinue | "
            "Select-Object Id,ProcessName,Path,StartTime | ConvertTo-Json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    process_info = json.loads(proc.stdout) if proc.stdout.strip() else None

    exe = Path(r"C:\Users\Omar\Code\OraeAevara\dist\desktop-tauri\tauri\OraeAevara.exe")
    ws_url = get_cdp_target()
    cdp_result = asyncio.run(cdp_eval(ws_url, PROBE_JS))
    value = cdp_result.get("result", {}).get("result", {}).get("value")

  # bundle marker scan
    bundle_markers = {}
    bundle_path = None
    bundle_sha = None
    bundle_size = None
    bundle_mtime = None
    if value and value.get("bundleScript"):
        bundle_url = value["bundleScript"]
        bundle_name = bundle_url.split("/")[-1]
        candidate = ROOT / "dist" / "desktop-tauri" / "frontend" / "dist" / "_expo" / "static" / "js" / "web" / bundle_name
        if candidate.is_file():
            bundle_path = str(candidate)
            text = candidate.read_text(encoding="utf-8", errors="replace")
            bundle_sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
            bundle_size = candidate.stat().st_size
            bundle_mtime = datetime.fromtimestamp(candidate.stat().st_mtime).isoformat()
            for m in [
                "cosmology_transport_constants:v1",
                "engine_time.rs:v1",
                "queryCosmologyEnvelope",
                "callWasmEngine",
                "orae_host_engine_query",
                "transport_constants",
                "ea38a59114b8de64",
                "9daaee37147d4acc",
            ]:
                bundle_markers[m] = m in text

    # cosmology python t at same instant
    sys.path.insert(0, str(ROOT))
    from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

    now_utc = datetime.now(timezone.utc)
    t_cosmology = mayan_seconds_since_epoch(now_utc)
    utc_ms = now_utc.timestamp() * 1000.0

    report = {
        "audit": "phase5k_live_runtime_identity",
        "timestamp_utc": now_utc.isoformat(),
        "process": process_info,
        "executable": {
            "path": str(exe),
            "sha256": sha256_file(exe) if exe.is_file() else None,
            "size": exe.stat().st_size if exe.is_file() else None,
            "mtime": datetime.fromtimestamp(exe.stat().st_mtime).isoformat() if exe.is_file() else None,
        },
        "tauri_frontendDist_config": "../../dist/artifacts/frontend",
        "cdp_ws_url": ws_url,
        "live_webview": value,
        "bundle_file_match": {
            "path": bundle_path,
            "sha256": bundle_sha,
            "size": bundle_size,
            "mtime": bundle_mtime,
            "markers": bundle_markers,
        },
        "cosmology_reference": {
            "utc_iso": now_utc.isoformat(),
            "utc_ms": utc_ms,
            "t_cosmology": t_cosmology,
        },
    }

    if value and value.get("calendarNow", {}).get("result", {}).get("mayan_atomic_s") is not None:
        t_live = float(value["calendarNow"]["result"]["mayan_atomic_s"])
        report["delta_t_live_minus_cosmology"] = t_live - t_cosmology
        report["delta_t_seconds_rounded"] = round(t_live - t_cosmology, 3)

    out = ROOT / "legacy" / "scratch" / "phase5k_live_report.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(out.read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
