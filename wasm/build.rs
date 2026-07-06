use sha2::{Digest, Sha256};
use std::{env, fs, path::Path};

fn sha256_hex(bytes: &[u8]) -> String {
    let hash = Sha256::digest(bytes);
    hash.iter().map(|b| format!("{b:02x}")).collect()
}

fn verify_transport_constants() {
    let manifest_path = Path::new("generated/transport_constants.manifest.json");
    let rust_path = Path::new("generated/transport_constants.rs");
    let cosmology_constants = Path::new("../COSMOLOGY/utils/constants.py");

    println!("cargo:rerun-if-changed=generated/transport_constants.manifest.json");
    println!("cargo:rerun-if-changed=generated/transport_constants.rs");
    println!("cargo:rerun-if-changed=../COSMOLOGY/utils/constants.py");

    let manifest_bytes = fs::read(manifest_path).unwrap_or_else(|_| {
        panic!(
            "missing {manifest_path:?} — run: python scripts/build/export_transport_constants.py"
        );
    });
    let rust_bytes = fs::read(rust_path).unwrap_or_else(|_| {
        panic!(
            "missing {rust_path:?} — run: python scripts/build/export_transport_constants.py"
        );
    });
    let cosmology_bytes = fs::read(cosmology_constants).unwrap_or_else(|_| {
        panic!("missing COSMOLOGY constants source: {cosmology_constants:?}");
    });

    let manifest: serde_json::Value = serde_json::from_slice(&manifest_bytes).unwrap_or_else(|e| {
        panic!("invalid transport constants manifest JSON: {e}");
    });

    let source_sha = manifest["source_sha256"]
        .as_str()
        .expect("manifest missing source_sha256");
    let rust_sha = manifest["generated_rust_sha256"]
        .as_str()
        .expect("manifest missing generated_rust_sha256");

    let actual_source_sha = sha256_hex(&cosmology_bytes);
    if actual_source_sha != source_sha {
        panic!(
            "COSMOLOGY/utils/constants.py changed since last transport sync \
             (expected sha256 {source_sha}, found {actual_source_sha}) — \
             run: python scripts/build/export_transport_constants.py"
        );
    }

    let actual_rust_sha = sha256_hex(&rust_bytes);
    if actual_rust_sha != rust_sha {
        panic!(
            "wasm/generated/transport_constants.rs does not match manifest \
             (expected sha256 {rust_sha}, found {actual_rust_sha}) — \
             run: python scripts/build/export_transport_constants.py"
        );
    }
}

fn main() {
    verify_transport_constants();

    let golden_path = Path::new("golden/canonical_outputs.json");
    let pack_path = Path::new("calendar/artifact_pack.json");
    println!("cargo:rerun-if-changed=golden/canonical_outputs.json");
    println!("cargo:rerun-if-changed=calendar/artifact_pack.json");
    let bytes = fs::read(golden_path).expect("read golden/canonical_outputs.json");
    let _pack = fs::read(pack_path).expect("read calendar/artifact_pack.json");
    let hash = Sha256::digest(&bytes);
    let hex: String = hash.iter().map(|b| format!("{b:02x}")).collect();
    println!("cargo:rustc-env=GOLDEN_REGISTRY_HASH={hex}");
    let _ = env::var("CARGO_PKG_NAME");
}
