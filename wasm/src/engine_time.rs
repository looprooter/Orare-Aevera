//! Engine current time — consumes COSMOLOGY-synchronized transport constants (Phase 5J).

include!(concat!(
    env!("CARGO_MANIFEST_DIR"),
    "/generated/transport_constants.rs"
));

const _: () = assert!(MAYAN_EPOCH_UNIX_MS == 1_356_088_297_000.0);

#[link(wasm_import_module = "orae_host")]
extern "C" {
    fn orae_host_utc_unix_ms() -> f64;
}

#[cfg(target_arch = "wasm32")]
pub fn resolve_current_mayan_atomic_s() -> f64 {
    let utc_ms = unsafe { orae_host_utc_unix_ms() };
    (utc_ms - MAYAN_EPOCH_UNIX_MS) / 1000.0
}

#[cfg(not(target_arch = "wasm32"))]
pub fn resolve_current_mayan_atomic_s() -> f64 {
    use std::time::{SystemTime, UNIX_EPOCH};
    let utc_ms = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64() * 1000.0)
        .unwrap_or(MAYAN_EPOCH_UNIX_MS);
    (utc_ms - MAYAN_EPOCH_UNIX_MS) / 1000.0
}

#[cfg(test)]
mod tests {
    use super::MAYAN_EPOCH_UNIX_MS;

    #[test]
    fn mayan_epoch_unix_ms_matches_cosmology_export() {
        assert_eq!(MAYAN_EPOCH_UNIX_MS, 1_356_088_297_000.0);
    }
}
