#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

mod engine_guard;

use std::io::Write;
use std::path::PathBuf;
use std::process::{Command, Stdio};

use engine_guard::{assert_release_shell, is_release_runtime, validate_engine_request};

fn engine_python() -> String {
    std::env::var("ORAE_ENGINE_PYTHON").unwrap_or_else(|_| {
        if cfg!(target_os = "windows") {
            "python".to_string()
        } else {
            "python3".to_string()
        }
    })
}

fn engine_working_dir() -> PathBuf {
    std::env::var("ORAE_PACKAGE_ROOT")
        .map(PathBuf::from)
        .unwrap_or_else(|_| {
            std::env::current_exe()
                .ok()
                .and_then(|p| p.parent().map(|d| d.to_path_buf()))
                .unwrap_or_else(|| PathBuf::from("."))
        })
}

#[tauri::command]
fn engine_query(request: String) -> Result<String, String> {
    if is_release_runtime() {
        validate_engine_request(&request)?;
    }

    let mut child = Command::new(engine_python())
        .args(["-m", "engine.query"])
        .current_dir(engine_working_dir())
        .env("ORACLE_CALENDAR_MODE", "artifact")
        .env("ORAE_PRODUCT_RUNTIME", "release")
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("failed to spawn embedded engine: {e}"))?;

    child
        .stdin
        .take()
        .ok_or_else(|| "engine stdin unavailable".to_string())?
        .write_all(request.as_bytes())
        .map_err(|e| format!("engine stdin write failed: {e}"))?;

    let output = child
        .wait_with_output()
        .map_err(|e| format!("engine process failed: {e}"))?;

    let stdout = String::from_utf8_lossy(&output.stdout).to_string();
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!("engine query failed: {stderr}{stdout}"));
    }

    Ok(stdout)
}

fn main() {
    assert_release_shell();
    tauri::Builder::default()
        .invoke_handler(tauri::generate_handler![engine_query])
        .run(tauri::generate_context!())
        .expect("error while running Orae Aevara desktop shell");
}
