//! Phase 25.2 — Tauri release shell guard.
//! Only ``engine_query`` IPC is permitted; no HTTP/localhost in release mode.

use std::env;

pub const ALLOWED_COMMAND: &str = "engine_query";

pub fn is_release_runtime() -> bool {
    env::var("ORAE_PRODUCT_RUNTIME")
        .map(|v| v.eq_ignore_ascii_case("release"))
        .unwrap_or(false)
}

pub fn assert_release_shell() {
    if is_release_runtime() {
        eprintln!("Orae Aevara: release shell — embedded engine only (no FastAPI/HTTP)");
    }
}

pub fn validate_engine_request(request: &str) -> Result<(), String> {
    if request.trim().is_empty() {
        return Err("engine request must not be empty".into());
    }
    let value: serde_json::Value =
        serde_json::from_str(request).map_err(|e| format!("invalid engine JSON: {e}"))?;
    let obj = value
        .as_object()
        .ok_or_else(|| "engine request must be a JSON object".to_string())?;
    let op = obj
        .get("op")
        .and_then(|v| v.as_str())
        .ok_or_else(|| "engine request missing string field: op".to_string())?;
    if op.trim().is_empty() {
        return Err("engine op must not be empty".to_string());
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

pub fn reject_disallowed_command(command: &str) -> Result<(), String> {
    if command != ALLOWED_COMMAND {
        return Err(format!(
            "release shell allows only '{ALLOWED_COMMAND}', got '{command}'"
        ));
    }
    Ok(())
}
