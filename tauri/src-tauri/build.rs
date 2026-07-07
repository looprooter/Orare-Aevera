fn main() {
  let manifest_dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR"));
  let fpr = manifest_dir.join("../../dist/artifacts/frontend/.orae-frontend-provenance.json");
  if fpr.exists() {
    println!("cargo:rerun-if-changed={}", fpr.display());
  }
  tauri_build::build()
}
