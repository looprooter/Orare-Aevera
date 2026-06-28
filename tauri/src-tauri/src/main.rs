#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod engine_guard;

use engine_guard::assert_release_shell;

/// Phase 26C P0 — Tauri is a WASM-only desktop shell.
/// Engine execution lives in the bundled frontend (engine.wasm via Contract v1).
fn main() {
    assert_release_shell();
    tauri::Builder::default()
        .run(tauri::generate_context!())
        .expect("error while running Orae Aevara desktop shell");
}
