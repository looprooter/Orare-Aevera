//! Engine current time — mirrors COSMOLOGY/time/atomic_time.py (Phase 10.8).

/// Mayan epoch: 2012-12-21 11:11:37 UTC in Unix milliseconds.
const MAYAN_EPOCH_UNIX_MS: f64 = 1_355_332_297_000.0;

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
