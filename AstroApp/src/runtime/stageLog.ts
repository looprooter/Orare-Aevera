/**
 * R-2.5 — Unmistakable Android runtime stage markers.
 *
 * Logcat / Metro filter:  `[Orae STAGE]`
 * Each stage emits exactly one of: PASS | FAIL | BEGIN
 */

export type StageResult = "BEGIN" | "PASS" | "FAIL";

const PREFIX = "[Orae STAGE]";

export function stageBegin(stage: string, detail?: string): void {
  emit("BEGIN", stage, detail);
}

export function stagePass(stage: string, detail?: string): void {
  emit("PASS", stage, detail);
}

export function stageFail(stage: string, detail?: string): void {
  emit("FAIL", stage, detail);
}

function emit(result: StageResult, stage: string, detail?: string): void {
  const line = detail
    ? `${PREFIX} ${result} ${stage} — ${detail}`
    : `${PREFIX} ${result} ${stage}`;
  if (result === "FAIL") {
    console.error(line);
  } else {
    console.log(line);
  }
}

/** Canonical ordered stages for R-2.5 / R-3 audits. */
export const STAGE = {
  LAUNCH_APP: "Launch App",
  HOSTBRIDGE_MOUNTED: "HostBridge mounted",
  WEBVIEW_CREATED: "WebView created",
  HOST_HTML_LOADED: "host.html loaded",
  HOST_JS_EXECUTED: "host.js executed",
  LOAD_PYODIDE: "loadPyodide()",
  PYTHON_READY: "Python ready",
  RUNTIME_BUNDLE_MOUNTED: "Runtime Bundle mounted",
  COSMOLOGY_IMPORTED: "COSMOLOGY imported",
  HEARTBEAT: "heartbeat",
  COSMOLOGY_STATE: "run cosmology.state(t)",
  RESULT_RETURNED: "return result",
  RENDER_UI: "render UI",
  // Supporting stages
  ASSETS_MATERIALIZED: "assets materialized",
  HOST_INIT: "host.init",
  CALENDAR_READY: "Calendar ready",
  BOOTSTRAP: "Runtime bootstrap",
  BACKEND_PROVIDER: "BackendProviderRelease",
} as const;
