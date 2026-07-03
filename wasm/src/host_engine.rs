//! Host engine delegation for temporal cosmology execution (Phase 10.8).

const HOST_QUERY_OK: i32 = 1;
const HOST_QUERY_UNAVAILABLE: i32 = 0;
const HOST_QUERY_ERROR: i32 = -1;

#[link(wasm_import_module = "orae_host")]
extern "C" {
    fn orae_host_engine_query(
        input_ptr: i32,
        input_len: i32,
        output_ptr: i32,
        output_cap: i32,
    ) -> i32;
}

/// Returns host-produced envelope JSON when the reference engine is available.
#[cfg(target_arch = "wasm32")]
pub fn try_host_query(input: &str, output: &mut [u8]) -> Option<String> {
    let status = unsafe {
        orae_host_engine_query(
            input.as_ptr() as i32,
            input.len() as i32,
            output.as_mut_ptr() as i32,
            output.len() as i32,
        )
    };
    match status {
        HOST_QUERY_OK => {
            let end = output.iter().position(|&b| b == 0).unwrap_or(output.len());
            std::str::from_utf8(&output[..end])
                .ok()
                .map(str::to_string)
        }
        _ => None,
    }
}

#[cfg(not(target_arch = "wasm32"))]
pub fn try_host_query(_input: &str, _output: &mut [u8]) -> Option<String> {
    None
}
