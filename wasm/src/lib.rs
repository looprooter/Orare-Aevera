//! WASM transport — calendar artifact execution; cosmology via host engine mirror (Phase 10.9D).

mod calendar_artifact;
mod engine_time;
mod host_engine;

use serde_json::{Map, Value};
use std::sync::OnceLock;

const GOLDEN_JSON: &str = include_str!("../golden/canonical_outputs.json");
const ENGINE_CONTRACT_VERSION: &str = "v1";
const ENGINE_IMPLEMENTATION_VERSION: &str = "3.0.0";
const CERTIFIED_ARTIFACT_ID: &str = "calendar_v1-1-1";
const UNRESOLVED: &str = "UNRESOLVED_CONTRACT_STATE";

const MAX_IO_BYTES: usize = 4_194_304;

static GOLDEN: OnceLock<Map<String, Value>> = OnceLock::new();
static mut OUTPUT: [u8; MAX_IO_BYTES] = [0; MAX_IO_BYTES];
static mut OUTPUT_LEN: usize = 0;

/// Certification oracle only — not used in runtime execute path (Phase 10.9D).
#[allow(dead_code)]
fn golden_map() -> &'static Map<String, Value> {
    GOLDEN.get_or_init(|| {
        let root: Value = serde_json::from_str(GOLDEN_JSON)
            .expect("invalid embedded golden canonical_outputs.json");
        root.as_object().cloned().unwrap_or_default()
    })
}

fn calendar_op(operation: &str) -> bool {
    operation.starts_with("calendar") || operation == "validation.snapshot"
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
    if calendar_op(operation) {
        meta.insert(
            "artifact_version".into(),
            Value::String(CERTIFIED_ARTIFACT_ID.into()),
        );
    }
    meta
}

fn success_envelope(operation: &str, result: Value) -> String {
    let mut envelope = Map::new();
    envelope.insert("status".into(), Value::String("ok".into()));
    envelope.insert("result".into(), result);
    envelope.insert(
        "metadata".into(),
        Value::Object(build_metadata(operation)),
    );
    envelope.insert("ok".into(), Value::Bool(true));
    serde_json::to_string(&Value::Object(envelope)).unwrap_or_else(|_| "{}".into())
}

fn error_envelope(operation: &str, message: &str) -> String {
    error_envelope_with_details(operation, message, None)
}

fn error_envelope_with_details(
    operation: &str,
    message: &str,
    error_details: Option<Map<String, Value>>,
) -> String {
    let mut envelope = Map::new();
    envelope.insert("status".into(), Value::String("error".into()));
    envelope.insert("result".into(), Value::Object(Map::new()));
    envelope.insert(
        "metadata".into(),
        Value::Object(build_metadata(operation)),
    );
    envelope.insert("ok".into(), Value::Bool(false));
    envelope.insert("error".into(), Value::String(message.into()));
    if let Some(details) = error_details {
        envelope.insert("error_details".into(), Value::Object(details));
    }
    serde_json::to_string(&Value::Object(envelope)).unwrap_or_else(|_| "{}".into())
}

fn params_from_input(input: &str) -> Map<String, Value> {
    serde_json::from_str::<Value>(input)
        .ok()
        .and_then(|v| v.get("params").and_then(Value::as_object).cloned())
        .unwrap_or_default()
}

fn op_from_input(input: &str) -> String {
    serde_json::from_str::<Value>(input)
        .ok()
        .and_then(|v| {
            v.get("op")
                .or_else(|| v.get("operation"))
                .and_then(Value::as_str)
                .map(str::to_string)
        })
        .unwrap_or_else(|| "unknown".to_string())
}

/// Delegate to host reference engine (Python mirror) — cosmology, health, etc.
fn execute_via_host(input: &str) -> String {
    let op = op_from_input(input);
    let mut buf = vec![0u8; MAX_IO_BYTES];
    match host_engine::try_host_query(input, &mut buf) {
        Some(envelope) => envelope,
        None => error_envelope(&op, "host engine unavailable"),
    }
}

/// Calendar → embedded artifact; all other ops → host engine (Python mirror).
fn execute(input: &str) -> String {
    let op = op_from_input(input);
    if calendar_artifact::is_calendar_op(&op) {
        let params = params_from_input(input);
        return match calendar_artifact::resolve_calendar(&op, &params) {
            Ok(result) => success_envelope(&op, result),
            Err(message) => error_envelope(&op, &message),
        };
    }
    execute_via_host(input)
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

/// WASM transport export: JSON request in → contract envelope JSON out.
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
    write_output(&execute(input_str))
}

#[no_mangle]
pub extern "C" fn engine_query_output_ptr() -> *const u8 {
    unsafe { OUTPUT.as_ptr() }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn golden_embedded_for_certification_only() {
        assert!(!golden_map().is_empty());
    }
}
