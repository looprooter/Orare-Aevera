//! WASM transport — certification replay I/O only (no dispatch, validation, or normalization).
//! Golden envelopes are embedded at build time from ReleaseEngineRuntime (engine authority).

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

fn unresolved_envelope(input: &str) -> String {
    let op = op_from_input(input);
    let params = params_from_input(input);
    let mut details = Map::new();
    details.insert("op".into(), Value::String(op.clone()));
    details.insert("params".into(), Value::Object(params));
    details.insert(
        "reason_code".into(),
        Value::String("golden_key_miss".into()),
    );
    details.insert("missing_fields".into(), Value::Array(vec![]));
    details.insert("wire_key".into(), Value::String(input.to_string()));
    error_envelope_with_details(&op, UNRESOLVED, Some(details))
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

/// Certification replay: lookup precomputed envelope by build-time canonical request key.
fn execute(input: &str) -> String {
    match golden_map().get(input) {
        Some(Value::String(cached)) => cached.clone(),
        _ => unresolved_envelope(input),
    }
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

/// WASM transport export: JSON request in → certification envelope JSON out.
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
    fn golden_embedded() {
        assert!(!golden_map().is_empty());
    }
}
