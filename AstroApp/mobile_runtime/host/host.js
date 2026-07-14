/**
 * R-2 — Embedded browser Pyodide host (runs inside WebView, not Hermes).
 *
 * Owns: loadPyodide, Runtime Bundle asset consumption via file:// URLs,
 * COSMOLOGY VFS mount, cosmology.execute responses.
 */
(function () {
  "use strict";

  var PROTOCOL = 1;
  var pyodide = null;
  var initialized = false;
  var busy = false;

  function post(msg) {
    msg.protocol = PROTOCOL;
    var json = JSON.stringify(msg);
    if (window.ReactNativeWebView && window.ReactNativeWebView.postMessage) {
      window.ReactNativeWebView.postMessage(json);
    } else if (window.parent && window.parent !== window) {
      window.parent.postMessage(json, "*");
    }
  }

  function lifecycle(state, detail) {
    post({ type: "lifecycle", state: state, detail: detail || undefined });
  }

  function log(level, message) {
    post({ type: "log", level: level, message: String(message) });
  }

  function stage(result, name, detail) {
    var line = detail
      ? "[Orae STAGE] " + result + " " + name + " — " + detail
      : "[Orae STAGE] " + result + " " + name;
    log(result === "FAIL" ? "error" : "info", line);
  }

  function reply(id, success, result, error) {
    post({
      id: id,
      success: success,
      result: success ? result : undefined,
      error: success ? undefined : error || "unknown error",
    });
  }

  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var script = document.createElement("script");
      script.src = src;
      script.async = true;
      script.onload = function () {
        resolve();
      };
      script.onerror = function () {
        reject(new Error("Failed to load script: " + src));
      };
      document.head.appendChild(script);
    });
  }

  function normalizeIndexURL(url) {
    if (!url) return url;
    return url.endsWith("/") ? url : url + "/";
  }

  var VFS_ROOT = "/cosmology_repo";
  var INCLUDE_PREFIXES = [
    "COSMOLOGY/public/",
    "COSMOLOGY/core/",
    "COSMOLOGY/ephemeris/",
    "COSMOLOGY/astronomy/",
    "COSMOLOGY/orientation/",
    "COSMOLOGY/time/",
    "COSMOLOGY/utils/",
    "COSMOLOGY/output/",
    "COSMOLOGY/metadata/",
    "COSMOLOGY/reference/",
    "COSMOLOGY/bodies/",
    "COSMOLOGY/diagnostics/",
    "COSMOLOGY/models/",
    "COSMOLOGY/__init__.py",
  ];
  var EXCLUDE_DIR_NAMES = {
    observatory: true,
    accuracy: true,
    stability: true,
    validation: true,
    api: true,
    engine: true,
  };

  async function mountCosmologyFromZip(url) {
    log("info", "Fetching cosmology zip: " + url);
    var response = await fetch(url);
    if (!response.ok) {
      throw new Error("cosmology zip fetch failed: " + response.status);
    }
    var buffer = await response.arrayBuffer();
    var path = "/tmp/cosmology_bundle.zip";
    pyodide.FS.writeFile(path, new Uint8Array(buffer));
    await pyodide.runPythonAsync(
      [
        "import zipfile, os",
        "VFS_ROOT = " + JSON.stringify(VFS_ROOT),
        "INCLUDE = " + JSON.stringify(INCLUDE_PREFIXES),
        "EXCLUDE = set(" + JSON.stringify(Object.keys(EXCLUDE_DIR_NAMES)) + ")",
        "def allowed(rel):",
        "    if not rel.startswith('COSMOLOGY/'):",
        "        return False",
        "    parts = rel.split('/')",
        "    if any(p in EXCLUDE for p in parts):",
        "        return False",
        "    return any(rel.startswith(p) for p in INCLUDE)",
        "os.makedirs(VFS_ROOT, exist_ok=True)",
        "with zipfile.ZipFile(" + JSON.stringify(path) + ") as zf:",
        "    for name in zf.namelist():",
        "        if not name.endswith('.py'):",
        "            continue",
        "        if not allowed(name):",
        "            continue",
        "        target = VFS_ROOT + '/' + name",
        "        os.makedirs(os.path.dirname(target), exist_ok=True)",
        "        with zf.open(name) as src, open(target, 'wb') as dst:",
        "            dst.write(src.read())",
      ].join("\n"),
    );

    await pyodide.runPythonAsync(
      [
        "import sys",
        'if "' + VFS_ROOT + '" not in sys.path:',
        '    sys.path.insert(0, "' + VFS_ROOT + '")',
        "from COSMOLOGY.public.api import CosmologyAPI",
        "_api = CosmologyAPI()",
        "def _resolve_t(t):",
        "    if t is None:",
        "        from datetime import datetime, timezone",
        "        from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch",
        "        return float(mayan_seconds_since_epoch(datetime.now(timezone.utc)))",
        "    return float(t)",
        "def cosmology_compute(t):",
        "    return _api.compute(_resolve_t(t))",
        "def cosmology_live(t, include_direct=False, include_derived=False):",
        "    return _api.live(_resolve_t(t), include_direct=bool(include_direct), include_derived=bool(include_derived))",
        "def cosmology_field_metadata():",
        "    return _api.field_metadata()",
      ].join("\n"),
    );
    log("info", "COSMOLOGY mounted and bridged");
  }

  async function initHost(payload) {
    if (initialized && pyodide) {
      return { already: true };
    }
    lifecycle("initializing", "loading pyodide");
    stage("BEGIN", "loadPyodide()");
    var indexURL = normalizeIndexURL(payload.indexURL);
    var cosmologyBundleURL = payload.cosmologyBundleURL;
    if (!indexURL || !cosmologyBundleURL) {
      stage("FAIL", "host.init", "missing indexURL or cosmologyBundleURL");
      throw new Error("host.init requires indexURL and cosmologyBundleURL");
    }

    log("info", "Loading pyodide.js from " + indexURL);
    await loadScript(indexURL + "pyodide.js");
    if (typeof loadPyodide !== "function") {
      stage("FAIL", "loadPyodide()", "loadPyodide global missing");
      throw new Error("loadPyodide global missing after script load");
    }
    log("info", "Starting loadPyodide");
    pyodide = await loadPyodide({ indexURL: indexURL });
    stage("PASS", "loadPyodide()");
    stage("PASS", "Python ready");
    log("info", "Pyodide ready; mounting COSMOLOGY");
    stage("BEGIN", "Runtime Bundle mounted");
    await mountCosmologyFromZip(cosmologyBundleURL);
    stage("PASS", "Runtime Bundle mounted", cosmologyBundleURL);
    stage("PASS", "COSMOLOGY imported");
    initialized = true;
    lifecycle("ready", "pyodide+cosmology ready");
    return {
      pyodide: true,
      cosmology: true,
      bundleId: payload.bundleId || null,
    };
  }

  async function executeCosmology(payload) {
    if (!pyodide || !initialized) {
      throw new Error("Pyodide host not initialized");
    }
    var op = payload.op || "";
    if (op === "state.query") {
      op = "cosmology.state";
    }
    var params = payload.params || {};
    var t = params.t === undefined || params.t === null ? null : Number(params.t);

    pyodide.globals.set("_bridge_args", null);
    var result;
    if (op === "cosmology.state") {
      pyodide.globals.set("_bridge_args", [t]);
      result = await pyodide.runPythonAsync(
        "import json\njson.dumps(cosmology_compute(*_bridge_args))",
      );
    } else if (op === "cosmology.live") {
      pyodide.globals.set("_bridge_args", [
        t,
        Boolean(params.include_direct),
        Boolean(params.include_derived),
      ]);
      result = await pyodide.runPythonAsync(
        "import json\njson.dumps(cosmology_live(*_bridge_args))",
      );
    } else if (op === "cosmology.metadata.fields") {
      result = await pyodide.runPythonAsync(
        "import json\njson.dumps(cosmology_field_metadata())",
      );
    } else {
      throw new Error("unsupported cosmology op: " + op);
    }
    return typeof result === "string" ? JSON.parse(result) : result;
  }

  async function handleRequest(msg) {
    var id = msg.id;
    var command = msg.command;
    try {
      busy = true;
      lifecycle("busy", command);
      var result;
      if (command === "host.ping") {
        result = { pong: true, initialized: initialized };
      } else if (command === "host.status") {
        result = {
          initialized: initialized,
          lifecycle: initialized ? "ready" : "initializing",
        };
      } else if (command === "host.init") {
        result = await initHost(msg.payload || {});
      } else if (command === "cosmology.execute") {
        result = await executeCosmology(msg.payload || {});
      } else if (command === "run_python") {
        if (!pyodide) throw new Error("Pyodide not ready");
        var payload = msg.payload || {};
        var globalsMap = payload.globals || {};
        var keys = Object.keys(globalsMap);
        for (var gi = 0; gi < keys.length; gi++) {
          pyodide.globals.set(keys[gi], globalsMap[keys[gi]]);
        }
        result = await pyodide.runPythonAsync(payload.code || "");
      } else if (command === "host.shutdown") {
        pyodide = null;
        initialized = false;
        lifecycle("shutdown");
        result = { shutdown: true };
      } else {
        throw new Error("unknown command: " + command);
      }
      reply(id, true, result);
      if (initialized) {
        lifecycle("idle");
      }
    } catch (err) {
      var message = err && err.message ? err.message : String(err);
      log("error", message);
      reply(id, false, null, message);
      lifecycle("failed", message);
    } finally {
      busy = false;
    }
  }

  function onMessage(event) {
    var data = event && event.data !== undefined ? event.data : event;
    if (typeof data !== "string") {
      try {
        data = JSON.stringify(data);
      } catch (e) {
        return;
      }
    }
    var msg;
    try {
      msg = JSON.parse(data);
    } catch (e) {
      return;
    }
    if (!msg || msg.protocol !== PROTOCOL || typeof msg.id !== "number") {
      return;
    }
    handleRequest(msg);
  }

  document.addEventListener("message", onMessage);
  window.addEventListener("message", onMessage);
  // React Native WebView often delivers via document.
  window.__ORAE_HOST_ON_MESSAGE__ = onMessage;

  lifecycle("idle", "bridge_dom_ready");
  stage("PASS", "host.js executed");
  log("info", "Orae Pyodide host.html bridge ready");
})();
