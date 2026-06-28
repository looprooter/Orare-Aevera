//! Phase 26C P0 — Tauri release shell guard (validation/logging only).
//! Engine execution is WASM in the bundled frontend — no Python subprocess.

use std::env;

pub fn is_release_runtime() -> bool {
    env::var("ORAE_PRODUCT_RUNTIME")
        .map(|v| v.eq_ignore_ascii_case("release"))
        .unwrap_or(false)
}

pub fn assert_release_shell() {
    if is_release_runtime() {
        eprintln!("Orae Aevara: release shell — WASM engine only (no FastAPI, no Python engine)");
    }
}

/// Optional Contract v1 input sanitization (for future diagnostics; not wired to IPC).
pub fn validate_engine_request(request: &str) -> Result<(), String> {
    if request.trim().is_empty() {
        return Err("engine request must not be empty".into());
    }
    let value: serde_json::Value =
        serde_json::from_str(request).map_err(|e| format!("invalid engine JSON: {e}"))?;
    let obj = value
        .as_object()
        .ok_or_else(|| "engine request must be a JSON object".to_string())?;
    let has_op = obj.get("op").and_then(|v| v.as_str()).filter(|s| !s.is_empty());
    let has_operation = obj
        .get("operation")
        .and_then(|v| v.as_str())
        .filter(|s| !s.is_empty());
    if has_op.is_none() && has_operation.is_none() {
        return Err("engine request missing operation or op".to_string());
    }
    for forbidden in ["http://", "https://", "localhost", "127.0.0.1"] {
        if request.contains(forbidden) {
            return Err(format!(
                "release engine request must not contain network reference: {forbidden}"
            ));
        }
    }
    Ok(())
}
