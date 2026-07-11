<!-- HISTORICAL_ARCHIVE_NOTICE -->
> # Historical Archive Notice
>
> This document describes a prior Runtime development state.
>
> It is preserved for provenance and engineering history.
>
> It is **NOT** authoritative for Runtime 1.0.
>
> Current Runtime authority: [`docs/runtime/README.md`](../../../../runtime/README.md)

---
# Runtime Bundle Format

**Status:** Canonical Â· OBS-3C format reference  
**Schema:** `orae-runtime-bundle/v1`  
**Authority:** Runtime 1.0 Certified (R-5E)

Normative layout and manifest reference for the **Executable Runtime Bundle**. Architecture rationale: [RUNTIME_ARTIFACT_SPECIFICATION.md](./RUNTIME_ARTIFACT_SPECIFICATION.md).

---

## 1. Canonical Layout

```
dist/runtime_bundle/
â”œâ”€â”€ manifest.json
â”œâ”€â”€ engines/
â”‚   â”œâ”€â”€ calendar/
â”‚   â”‚   â”œâ”€â”€ engine.wasm
â”‚   â”‚   â”œâ”€â”€ wasmManifest.json
â”‚   â”‚   â”œâ”€â”€ aevara_state.json
â”‚   â”‚   â”œâ”€â”€ artifact_pack.json
â”‚   â”‚   â””â”€â”€ witnesses/
â”‚   â”‚       â””â”€â”€ contract.freeze.lock.json   (when present)
â”‚   â””â”€â”€ cosmology/
â”‚       â”œâ”€â”€ pyodide/
â”‚       â”‚   â”œâ”€â”€ pyodide.js
â”‚       â”‚   â”œâ”€â”€ pyodide.wasm
â”‚       â”‚   â”œâ”€â”€ pyodide_runtime_provenance.json
â”‚       â”‚   â”œâ”€â”€ stdlib/                       (extracted Python stdlib)
â”‚       â”‚   â””â”€â”€ wheels/
â”‚       â”‚       â””â”€â”€ pyodide-lock.json         (when present)
â”‚       â””â”€â”€ cosmology_bundle.zip
â””â”€â”€ witnesses/
    â”œâ”€â”€ uaec_manifest.json
    â”œâ”€â”€ .orae-cosmology-bundle-provenance.json
    â”œâ”€â”€ bundle_manifest.sha256
    â””â”€â”€ release.lock.json                   (when desktop release built)
```

Shell staging copies this tree verbatim to:

| Shell | Destination |
|-------|-------------|
| Expo | `AstroApp/assets/runtime_bundle/` |
| Web | `dist/artifacts/frontend/assets/runtime_bundle/` |
| Desktop | `dist/artifacts/desktop/assets/runtime_bundle/` |

---

## 2. Manifest Schema (`orae-runtime-bundle/v1`)

File: `manifest.json`

### 2.1 Top-level fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `schema` | string | yes | `orae-runtime-bundle/v1` |
| `bundle_version` | string | yes | Bundle format version (`1.0`) |
| `runtime_version` | string | yes | Certified Runtime compatibility (`1.0`) |
| `bundle_id` | string | yes | Content tree hash at assembly time |
| `timestamp` | string | yes | ISO8601 UTC assembly time |
| `engines` | object | yes | Engine package inventory |
| `scientific_packages` | object | yes | Scientific package versions |
| `substrates` | object | yes | Substrate â†’ engine mapping |
| `witnesses` | object | yes | Witness schema references |
| `capabilities` | object | yes | Routed operation families |
| `integrity` | object | yes | Hash policy |

### 2.2 Engines

#### `engines.calendar`

| Field | Description |
|-------|-------------|
| `engine_type` | `wasm` |
| `members` | List of calendar artifact filenames |
| `file_shas` | Map filename â†’ SHA256 |
| `scientific_embedded` | `["artifact_pack.json"]` (embedded in WASM) |
| `witness_refs` | Paths to freeze lock and UAEC manifest |
| `versions` | WASM and contract version constants |

#### `engines.cosmology`

| Field | Description |
|-------|-------------|
| `engine_type` | `pyodide` |
| `interpreter` | Pyodide runtime package descriptor |
| `interpreter.pyodide_version` | Pinned version (e.g. `0.27.7`) |
| `interpreter.root` | Relative path to pyodide directory |
| `interpreter.witness_ref` | Path to `pyodide_runtime_provenance.json` |
| `scientific_package` | Cosmology zip name, SHA256, provenance ref |

### 2.3 Substrates

```json
{
  "wasm": { "engine": "calendar" },
  "pyodide": { "engine": "cosmology" }
}
```

### 2.4 Capabilities

```json
{
  "calendar": ["calendar.*"],
  "cosmology": ["cosmology.*", "state.query"]
}
```

### 2.5 Integrity

```json
{
  "sha_policy": "enforce",
  "uaec_member": true
}
```

---

## 3. Witness Artifacts

### 3.1 `witnesses/bundle_manifest.sha256`

Single hex digest covering:

1. `manifest.json` bytes
2. All other bundle files (sorted by relative path), excluding this witness file

Used for bundle-level identity (S20).

### 3.2 `pyodide_runtime_provenance.json`

Schema: `orae-pyodide-runtime/v1`

```json
{
  "schema": "orae-pyodide-runtime/v1",
  "version": "0.27.7",
  "index_url_build_only": "https://cdn.jsdelivr.net/pyodide/v0.27.7/full/",
  "files": [
    { "name": "pyodide.js", "sha256": "..." },
    { "name": "pyodide.wasm", "sha256": "..." },
    { "name": "stdlib/...", "sha256": "..." }
  ]
}
```

### 3.3 UAEC and cosmology witnesses

| File | Schema |
|------|--------|
| `witnesses/uaec_manifest.json` | `orae-uaec/v1` |
| `witnesses/.orae-cosmology-bundle-provenance.json` | `orae-cosmology-bundle-provenance/v1` |
| `witnesses/release.lock.json` | `orae-release-lock/v1` (optional) |

---

## 4. ResolvedRuntimeBundle (`orae-resolved-runtime-bundle/v1`)

Emitted by `RuntimeBundleBuilder.resolve_bundle()` for OBS-3D substrate injection.

| Field | Description |
|-------|-------------|
| `schema` | `orae-resolved-runtime-bundle/v1` |
| `shell` | `canonical`, `expo`, `web`, or `desktop` |
| `bundle_root` | Absolute path to staged bundle |
| `manifest_path` | Absolute path to `manifest.json` |
| `bundle_witness` | Absolute path to `bundle_manifest.sha256` |
| `engines.calendar` | Resolved paths: `wasm`, `wasm_manifest`, `aevara_state`, `artifact_pack` |
| `engines.cosmology` | Resolved paths: `pyodide_index_dir`, `pyodide_js`, `pyodide_wasm`, `stdlib_dir`, `wheels_dir`, `cosmology_bundle` |
| `manifest` | Parsed manifest object |

Substrates must consume this descriptor in OBS-3D â€” not construct paths from environment defaults.

---

## 5. Completeness Checklist

A bundle passes `verify_completeness()` when all are present:

- [ ] `manifest.json`
- [ ] Calendar: `engine.wasm`, `wasmManifest.json`, `aevara_state.json`, `artifact_pack.json`
- [ ] Cosmology: `cosmology_bundle.zip`
- [ ] Pyodide: `pyodide.js`, `pyodide.wasm`, `stdlib/` (non-empty), `pyodide_runtime_provenance.json`
- [ ] `witnesses/uaec_manifest.json`
- [ ] `witnesses/bundle_manifest.sha256`
- [ ] Cosmology provenance matches live zip SHA
- [ ] Pyodide provenance matches all staged files

---

## 6. Versioning

| Version | Meaning |
|---------|---------|
| `bundle_version` | Format of this document's layout and manifest |
| `runtime_version` | Compatible certified Runtime (1.0) |
| `engines.*.versions` | Engine-specific release constants |
| `scientific_packages.*.version` | Scientific package identity |

Breaking layout changes increment `bundle_version` and require OBS architecture revision â€” not silent drift.

---

## 7. Cross-References

| Document | Role |
|----------|------|
| [RUNTIME_DISTRIBUTION_SPECIFICATION.md](./RUNTIME_DISTRIBUTION_SPECIFICATION.md) | Pipeline and API |
| [RUNTIME_ARTIFACT_SPECIFICATION.md](./RUNTIME_ARTIFACT_SPECIFICATION.md) | Architectural target |
| `buildlib/runtime_bundle.py` | Reference implementation |
