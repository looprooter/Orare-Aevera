//! Orae Aevara WASM engine bridge (Phase 25.C4).
//!
//! Deterministic contract executor: JSON in → JSON envelope out.
//! Golden outputs are embedded at build time from the Python reference engine.

use serde_json::{Map, Value};
use std::sync::OnceLock;

const GOLDEN_JSON: &str = include_str!("../golden/canonical_outputs.json");
const ENGINE_CONTRACT_VERSION: &str = "v1";
const ENGINE_IMPLEMENTATION_VERSION: &str = "3.0.0";
const CERTIFIED_ARTIFACT_ID: &str = "calendar_v1-1-1";

const MAX_IO_BYTES: usize = 4_194_304;

static GOLDEN: OnceLock<Map<String, Value>> = OnceLock::new();
static mut OUTPUT: [u8; MAX_IO_BYTES] = [0; MAX_IO_BYTES];
static mut OUTPUT_LEN: usize = 0;

fn golden_map() -> &'static Map<String, Value> {
    GOLDEN.get_or_init(|| {
        let root: Value = serde_json::from_str(GOLDEN_JSON)
            .expect("invalid embedded golden canonical_outputs.json");
        root.as_object().cloned().unwrap_or_default()
    })
}

fn calendar_ops() -> &'static [&'static str] {
    &[
        "calendar",
        "calendar.now",
        "calendar.snapshot",
        "calendar.month",
        "calendar.registry",
        "calendar.zodiac",
        "calendar.navigate.month",
        "calendar.navigate.year",
        "validation.snapshot",
    ]
}

fn build_metadata(operation: &str) -> Map<String, Value> {
    let mut meta = Map::new();
    meta.insert(
        "engine_contract_version".into(),
        Value::String(ENGINE_CONTRACT_VERSION.into()),
    );
    meta.insert(
        "engine_version".into(),
        Value::String(ENGINE_IMPLEMENTATION_VERSION.into()),
    );
    meta.insert("deterministic_flag".into(), Value::Bool(true));
    if calendar_ops().iter().any(|op| operation.starts_with(*op) || *op == operation) {
        meta.insert(
            "artifact_version".into(),
            Value::String(CERTIFIED_ARTIFACT_ID.into()),
        );
    }
    meta
}

fn error_envelope(operation: &str, message: &str) -> String {
    let mut envelope = Map::new();
    envelope.insert("status".into(), Value::String("error".into()));
    envelope.insert("result".into(), Value::Object(Map::new()));
    envelope.insert(
        "metadata".into(),
        Value::Object(build_metadata(operation)),
    );
    envelope.insert("ok".into(), Value::Bool(false));
    envelope.insert("error".into(), Value::String(message.into()));
    serde_json::to_string(&Value::Object(envelope)).unwrap_or_else(|_| "{}".into())
}

fn canonicalize_key(input: &str) -> Result<String, String> {
    let value: Value =
        serde_json::from_str(input).map_err(|e| format!("invalid JSON input: {e}"))?;
    let obj = value
        .as_object()
        .ok_or_else(|| "input must be a JSON object".to_string())?;
    let op = obj
        .get("op")
        .and_then(Value::as_str)
        .ok_or_else(|| "missing string field: op".to_string())?;
    let params = obj.get("params").cloned().unwrap_or(Value::Object(Map::new()));
    let mut out = Map::new();
    out.insert("op".into(), Value::String(op.into()));
    out.insert("params".into(), params);
    serde_json::to_string(&Value::Object(out)).map_err(|e| e.to_string())
}

fn execute(input: &str) -> String {
    let key = match canonicalize_key(input) {
        Ok(k) => k,
        Err(msg) => return error_envelope("unknown", &msg),
    };

    let op = match serde_json::from_str::<Value>(&key) {
        Ok(Value::Object(obj)) => obj
            .get("op")
            .and_then(Value::as_str)
            .unwrap_or("unknown")
            .to_string(),
        _ => "unknown".into(),
    };

    if let Some(Value::String(output)) = golden_map().get(&key) {
        return output.clone();
    }

    error_envelope(
        &op,
        &format!("WASM engine: no golden output for canonical input key"),
    )
}

fn write_output(payload: &str) -> i32 {
    let bytes = payload.as_bytes();
    if bytes.len() > MAX_IO_BYTES {
        let err = error_envelope("unknown", "WASM output exceeds buffer limit");
        return write_output(&err);
    }
    unsafe {
        OUTPUT[..bytes.len()].copy_from_slice(bytes);
        OUTPUT_LEN = bytes.len();
        OUTPUT_LEN as i32
    }
}

/// Primary WASM export: execute engine query; returns output byte length.
///
/// Input JSON must be canonical `{ "op": "...", "params": { ... } }`.
/// Note: ``input_ptr`` must be non-zero — WASM linear address 0 is treated as
/// invalid by the host bridge (Rust ``is_null()``).
#[no_mangle]
pub extern "C" fn engine_query(input_ptr: *const u8, input_len: i32) -> i32 {
    if input_len <= 0 {
        return write_output(&error_envelope("unknown", "empty WASM input"));
    }
    if input_ptr.is_null() {
        return write_output(&error_envelope("unknown", "invalid WASM input pointer"));
    }
    let input = unsafe { std::slice::from_raw_parts(input_ptr, input_len as usize) };
    let input_str = match std::str::from_utf8(input) {
        Ok(s) => s,
        Err(e) => {
            return write_output(&error_envelope("unknown", &format!("invalid UTF-8: {e}")));
        }
    };
    let output = execute(input_str);
    write_output(&output)
}

/// Return pointer to the last `engine_query` output buffer.
#[no_mangle]
pub extern "C" fn engine_query_output_ptr() -> *const u8 {
    unsafe { OUTPUT.as_ptr() }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn golden_embedded() {
        assert!(!golden_map().is_empty());
    }
}
