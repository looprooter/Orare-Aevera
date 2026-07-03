use sha2::{Digest, Sha256};
use std::{env, fs, path::Path};

fn main() {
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
