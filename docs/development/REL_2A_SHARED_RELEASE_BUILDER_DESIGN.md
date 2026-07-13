# REL-2A — Shared Release Builder Foundation Design

| Field | Value |
|-------|-------|
| **Program** | REL-2 — Platform Builders |
| **Phase** | REL-2A — Shared Release Builder Foundation Design |
| **Status** | Complete (architecture / design only) |
| **Authority** | REL-1A … REL-1E constitutions (frozen release law) |
| **Prerequisites** | REL-0A · REL-0B · REL-1A · REL-1B · REL-1C · REL-1D · REL-1E |
| **Date** | 2026-07-12 |
| **Constraint** | Design constitution only — no builders, installers, signing, CI, or BUILD_GRAPH changes |

---

## 0. Program law (inherited)

```text
BUILD_GRAPH produces certified artifacts.
Release Engineering consumes certified artifacts.
Platform builders wrap artifacts.
Platform builders never rebuild science.
```

There is **one** production graph: `docs/development/BUILD_GRAPH.md` / `scripts/build/build_project.py`.

REL-2 answers only:

> How do we turn an already-certified Orae artifact state into a platform-native user package?

REL-2 does **not** answer how Orae is built.

### Forbidden pattern

```text
build_windows_release.py
        │
        ▼
build_project.py   ← FORBIDDEN as packaging side effect
        │
        ▼
science
```

### Required pattern

```text
build_project.py
        │
        ▼
Certified Artifact Layer
        │
        ▼
Release Snapshot
        │
        ▼
REL-2 builders (via shared foundation)
        │
        ▼
Packages + platform package manifests
```

---

## 1. Shared release module responsibility

### Role

The shared foundation is a **release consumer layer**.

| Owns | Does not own |
|------|----------------|
| Snapshot load + validate | Artifact production |
| Canonical release paths | Runtime Bundle assembly |
| Package hashing for evidence | Science / Event Resolver |
| Platform package manifest emission | Release Certificate (REL-4) |
| Packaging Gate preflight / postflight | Snapshot *creation* (separate tool; see §9) |
| Fail-closed abort semantics | GitHub publish / signing ceremonies |

### Consumers

| Consumer | Phase |
|----------|-------|
| Windows builder | REL-2B |
| Linux builder | REL-2C |
| macOS builder | REL-2D |
| Android builder | REL-2E |
| iOS builder | REL-2F |

All platform builders **must** use this foundation. Platform-specific code may only add wrap/sign steps after preflight succeeds.

---

## 2. Directory placement (adopted)

### Evaluation

| Candidate | Pros | Cons |
|-----------|------|------|
| `scripts/release/` | Matches “release consumer” naming | Collides with top-level `release/` CLEAN-17 **shim → `buildlib/`** (`import release` ambiguity) |
| Shared code inside `buildlib/` | Path constants already exist | Mixes BUILD_GRAPH helpers with packaging consumers — blurs authority |
| `scripts/build/` only | Matches REL-1B entry-point names | Duplicates logic across five builders if no shared package |
| **`scripts/releng/`** | Clear “release engineering”; no import collision with `release` shim | Slightly different from sketch name |

### Decision

```text
scripts/
├── build/
│   ├── build_project.py              # sole science / artifact authority (UNCHANGED)
│   ├── build_windows_release.py      # REL-2B thin entry (future)
│   ├── build_linux_release.py        # REL-2C thin entry (future)
│   ├── build_macos_release.py        # REL-2D
│   ├── build_android_release.py      # REL-2E
│   └── build_ios_release.py          # REL-2F
│
└── releng/                           # shared release consumer foundation
    ├── __init__.py
    ├── common/
    │   ├── paths.py                  # canonical dist paths
    │   ├── snapshot.py               # Snapshot Reader
    │   ├── hashing.py                # SHA256 for packages / evidence
    │   ├── manifests.py              # platform package manifest I/O
    │   ├── validation.py             # Packaging Gate pre/post
    │   └── lifecycle.py              # shared builder orchestration hooks
    │
    ├── windows/                      # platform-specific wrap logic (REL-2B+)
    ├── linux/
    ├── macos/
    ├── android/
    └── ios/
```

### Why this preserves single BUILD_GRAPH authority

1. **`build_project.py` stays alone** as artifact producer under `scripts/build/`.  
2. **`scripts/releng/` never calls** Calendar, Cosmology, WASM rebuild, or Bundle regeneration.  
3. **Entry points keep REL-1B reserved names** under `scripts/build/build_*_release.py` as thin CLIs that import `releng.*` only.  
4. **`buildlib/` remains BUILD_GRAPH support**; releng may *read* path constants from `buildlib.dist_layout` where useful, but must not grow science build steps into `buildlib`.  
5. **Top-level `release/` shim** stays historical compatibility — REL-2 must not revive it as live packaging code.

### Naming note

Documentation may still say “scripts/release layer” colloquially. The **on-disk / import package name is `releng`**.

**Do not create this tree in REL-2A.** Creation begins with REL-2A implementation or REL-2B bootstrap under a follow-on coding phase — this document only freezes the layout.

---

## 3. Snapshot consumption model

### Snapshot Reader (`releng.common.snapshot`)

**Purpose:** Consume an existing Release Snapshot safely and consistently.

**Input path:**

```text
dist/release/snapshots/<snapshot_id>/snapshot_manifest.json
```

Schema: `orae.release_snapshot/v1` (REL-1C / REL-1D).

### Responsibilities

| Action | Required |
|--------|----------|
| Load JSON | Yes |
| Validate `schema` == `orae.release_snapshot/v1` | Yes |
| Require `snapshot_id`, product version, core artifact entries, witness references | Yes |
| Resolve artifact paths relative to repo root | Yes |
| Verify each required artifact file exists | Yes |
| Verify each required artifact `sha256` matches file bytes | Yes |
| Expose an immutable view (read-only structure / frozen dataclass) | Yes |
| Check Runtime certification reference for certified track | Yes (`PASS` required) |

### Must never

| Action | Status |
|--------|--------|
| Create a snapshot | Forbidden (separate snapshotter) |
| Modify / rewrite snapshot files | Forbidden |
| Repair missing artifacts | Forbidden |
| Rebuild / call `build_project.py` | Forbidden |
| Regenerate witnesses | Forbidden |
| Silently skip hash checks | Forbidden |

### Immutable artifact references

The Reader exposes something conceptually like:

```text
SnapshotView
├── snapshot_id
├── product.version
├── architecture.{runtime,calendar,cosmology}
├── artifacts: mapping of role → { path, sha256 }  # frozen
├── witnesses: mapping of role → { path, … }       # references only
└── runtime_certification: { path, status }
```

Builders receive **paths + expected digests**. They copy/wrap; they do not recompute science identity.

### Failure

Any missing file, schema error, or hash mismatch → **abort packaging** (non-zero exit). No warnings-as-success.

---

## 4. Release path management (`releng.common.paths`)

### Canonical roots

| Constant | Path | Plane |
|----------|------|-------|
| `DIST` | `dist/` | root |
| `ARTIFACTS` | `dist/artifacts/` | Artifact |
| `RUNTIME_BUNDLE` | `dist/runtime_bundle/` | Artifact-class |
| `PACKAGES` | `dist/packages/` | Package |
| `RELEASE` | `dist/release/` | Evidence |
| `SNAPSHOTS` | `dist/release/snapshots/` | Evidence |
| `PLATFORM_EVIDENCE` | `dist/release/platforms/` | Evidence |

### Rules

1. No platform builder invents alternate roots (`dist/installer/`, `out/`, etc.).  
2. Prefer extending / aligning with `buildlib.dist_layout` for artifact paths already defined there; add **release-plane** constants in `releng.common.paths` without relocating science outputs.  
3. Package outputs: `dist/packages/<platform>/…` only.  
4. Platform manifests: `dist/release/platforms/<platform>/package_manifest.json` only.  
5. Historical `dist/packages/installer/` and `portable/` placeholders (REL-1B) are **not** live targets for REL-2 builders.

---

## 5. Hashing utility (`releng.common.hashing`)

### Shared behavior

- Algorithm: **SHA-256** (hex lowercase), matching existing Orae witness style.  
- Used for: package file digests, evidence file digests, manifest fields.  

### Authority clarification

| Digest class | Authority |
|--------------|-----------|
| Artifact digests | BUILD_GRAPH witnesses + **snapshot pins** |
| Package digests | Releng hashing after package creation |
| Evidence digests | Releng hashing for manifests / checksums (REL-3+) |

```text
Release hashing does not replace artifact provenance.
```

If a builder’s input file hash ≠ snapshot pin → Packaging Gate FAIL (do not “re-hash and accept”).

---

## 6. Platform package manifest generator (`releng.common.manifests`)

### Output

```text
dist/release/platforms/<platform>/package_manifest.json
```

**Schema:** `orae.platform_package_manifest/v1` (REL-1D)

### Required fields

```json
{
  "schema": "orae.platform_package_manifest/v1",
  "platform": "windows",
  "package_path": "dist/packages/windows/OraeAevara-1.0.1-windows-portable.zip",
  "package_sha256": "<hex>",
  "derived_from_snapshot_id": "<snapshot_id>",
  "product": {
    "name": "Orae Aevara",
    "version": "1.0.1"
  },
  "architecture": {
    "runtime": "1.0",
    "calendar": "1.0",
    "cosmology": "<frozen lineage as in snapshot>"
  },
  "builder": {
    "name": "build_windows_release.py",
    "module": "releng.windows",
    "identity": "<tooling commit or version string when available>"
  },
  "created_at_utc": "<ISO-8601>"
}
```

### Must not

- Duplicate full science manifests inside the package manifest  
- Rewrite FPR / TER / `release.lock` / Cosmology provenance  
- Invent artifact digests that disagree with the snapshot  
- Claim Release Certificate or Runtime certification authority  

### Generator API (conceptual)

```text
write_platform_package_manifest(
    platform,
    package_path,
    package_sha256,
    snapshot: SnapshotView,
    builder_identity,
) -> Path
```

All platforms call the same writer.

---

## 7. Packaging Gate & builder lifecycle (`releng.common.validation` + `lifecycle`)

### Shared lifecycle (every platform)

```text
load snapshot
        ↓
validate snapshot          ← Artifact inputs frozen for this run
        ↓
prepare package            ← platform-specific wrap only
        ↓
hash package
        ↓
emit package manifest
        ↓
validate evidence output   ← postflight
        ↓
SUCCESS (or FAIL CLOSED)
```

### Preflight checks

| Check | Fail if |
|-------|---------|
| Snapshot path exists | Missing snapshot |
| Schema / required fields | Invalid snapshot |
| Required artifacts exist | Missing file |
| Artifact hashes match snapshot | Digest mismatch |
| Certified track Runtime cert | Not `PASS` when required |
| Output directories creatable | Permission / path errors |

### Postflight checks

| Check | Fail if |
|-------|---------|
| Package file exists at declared path | Missing package |
| `package_sha256` matches bytes | Hash mismatch |
| Manifest exists and parses | Missing / invalid manifest |
| `derived_from_snapshot_id` matches loaded snapshot | Identity drift |
| No writes under `dist/artifacts/` or `dist/runtime_bundle/` by builder | Science mutation detected (if detectable) |

### Failure behavior

```text
FAIL CLOSED.
```

| Forbidden | Status |
|-----------|--------|
| Warn and continue | Forbidden |
| Automatic `build_project.py` | Forbidden |
| Repair missing witnesses | Forbidden |
| Skip hash verification | Forbidden |

Exit non-zero; leave incomplete outputs either absent or clearly not success-marked (implementation must not emit a PASS manifest on failure).

### Signing (REL-1E) — deferred hook

Lifecycle may later insert `sign package` after hash / before or after manifest per REL-1E. **REL-2A does not implement signing.** Builders must not claim official signed status until keys exist.

---

## 8. Module interface summary

| Module | Primary types / functions (conceptual) |
|--------|------------------------------------------|
| `paths` | Root Path constants; `packages_dir(platform)`, `platform_manifest_path(platform)`, `snapshot_manifest_path(id)` |
| `snapshot` | `load_snapshot(snapshot_id \| path) -> SnapshotView` |
| `hashing` | `sha256_file(path) -> str` |
| `manifests` | `write_platform_package_manifest(...)` |
| `validation` | `preflight(snapshot)`, `postflight(package, manifest, snapshot)` |
| `lifecycle` | `run_packaging_gate(platform_fn, snapshot_id, …)` orchestration helper |

Platform packages under `releng.windows` etc. implement only `platform_fn`: wrap artifacts → write package file(s).

---

## 9. Snapshot creation (boundary clarification)

REL-2A shared foundation includes a **Snapshot Reader**, not a snapshot writer.

| Concern | Owner |
|---------|-------|
| Create `dist/release/snapshots/<id>/` | Separate **snapshotter** tool (recommended before or lockstep with REL-2B) |
| Consume snapshot | `releng.common.snapshot` |

REL-2A **non-goal:** implement snapshot generation.  
REL-2B **prerequisite:** at least one valid snapshot must exist (manual or snapshotter). Without it, Windows packaging must fail closed — that is correct.

---

## 10. REL-2A non-goals

| Item | Status |
|------|--------|
| Platform builders (Windows…iOS) | **Not implemented** |
| Installers / MSI / AppImage / DMG / APK / IPA | **Not implemented** |
| Portable ZIP creation | **Not implemented** (REL-2B) |
| Signing / keys | **Not implemented** |
| Release Certificate | **Not implemented** (REL-4) |
| Release Manifest aggregation | **Not implemented** (REL-3) |
| GitHub workflows / publishing | **Not implemented** |
| Snapshot generation tooling | **Not implemented** (adjacent prerequisite) |
| Modifications to `build_project.py` / science | **Forbidden** |
| Creating `scripts/releng/` on disk in this phase | **Not created** (design only) |

---

## 11. REL-2B Windows handoff requirements

Windows is first because `dist/artifacts/desktop/tauri/OraeAevara.exe` already exists (REL-1A).

### Recommended REL-2B milestone order

```text
Portable ZIP first
        ↓
Installer second (MSI / Inno / NSIS — product choice later)
```

Portable ZIP validates the release architecture without installer ecosystem complexity.

### Windows builder must

| Requirement | Detail |
|-------------|--------|
| **Consume** | `dist/release/snapshots/<id>/` via Snapshot Reader |
| **Produce** | `dist/packages/windows/` (e.g. `OraeAevara-<version>-windows-portable.zip`) |
| **Emit** | `dist/release/platforms/windows/package_manifest.json` |
| **Wrap** | Existing desktop artifacts (`dist/artifacts/desktop/`, `release.lock.json`, staged frontend/RB as present) |
| **Preserve** | `derived_from_snapshot_id` exactly |
| **Fail closed** | Shared Packaging Gate |
| **Never** | Rebuild Tauri, Runtime Bundle, WASM, Cosmology, or call `build_project.py` |

### Windows builder must not decide alone

| Topic | Constraint |
|-------|------------|
| Paths | Only via `releng.common.paths` |
| Manifest schema | Only via `releng.common.manifests` |
| Hash algorithm | Only via `releng.common.hashing` |
| Signing | Follow REL-1E when implemented; unsigned outputs must not be labeled official certified release |

### Suggested CLI (future)

```text
poetry run python scripts/build/build_windows_release.py --snapshot-id <id>
```

Optional: `--snapshot-path` absolute/relative path to `snapshot_manifest.json`.

### Success proof for REL-2B

A developer can:

```text
build_project.py
        ↓
Runtime certification
        ↓
Create snapshot (external/snapshotter)
        ↓
build_windows_release.py --snapshot-id <id>
        ↓
dist/packages/windows/…
        ↓
dist/release/platforms/windows/package_manifest.json
```

and prove:

1. Package came from snapshot  
2. Snapshot came from certified artifacts  
3. Science was never rebuilt  
4. Evidence chain is intact  

---

## 12. REL-2C–REL-2F (preview)

Same shared foundation; only wrap stage differs.

| Phase | Platform | Notes |
|-------|----------|-------|
| REL-2C | Linux | AppImage/Flatpak from snapshot; no science rebuild |
| REL-2D | macOS | `.app`/`.dmg` when desktop artifacts exist on macOS hosts |
| REL-2E | Android | Expo/EAS packaging only |
| REL-2F | iOS | Expo/Xcode/EAS packaging only |

Each emits `dist/release/platforms/<platform>/package_manifest.json` through the same generator.

---

## Files Created

| File |
|------|
| `docs/development/REL_2A_SHARED_RELEASE_BUILDER_DESIGN.md` |

## Files Modified

**None.**

## Provenance Chain Status

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| Scientific behavior | **UNCHANGED** |
| `build_project.py` / BUILD_GRAPH | **UNCHANGED** |
| `scripts/releng/` | **NOT CREATED** |
| Platform builders | **NOT CREATED** |
| Signing / CI / publish | **NOT CREATED** |

## Deviations from REL-1A through REL-1E

| Topic | Resolution |
|-------|------------|
| REL-1B entry points under `scripts/build/build_*_release.py` | **Preserved** as thin CLIs |
| Shared package location sketch `scripts/release/` | **Adopted as `scripts/releng/`** to avoid collision with top-level `release/` shim → `buildlib/` |
| REL-1D evidence paths | **Unchanged** |
| REL-1E signing | Hook only; no implementation |

No contract violations.

## Remaining Work

| Phase | Work |
|-------|------|
| **Snapshotter** (adjacent) | Create `dist/release/snapshots/<id>/` after Artifact Gate — required before packaging can succeed |
| **REL-2A implementation** (optional bootstrap) | Create `scripts/releng/common/*` per this design before or with REL-2B |
| **REL-2B** | Windows portable ZIP (+ later installer) using shared foundation |
| **REL-2C** | Linux |
| **REL-2D** | macOS |
| **REL-2E** | Android |
| **REL-2F** | iOS |
| **REL-3** | Release aggregation / `release_manifest.json` |
| **REL-4** | Release Certificate + distribution automation |

---

## Success criteria checklist

| Criterion | Met? |
|-----------|------|
| Shared module responsibility defined | **Yes** |
| Directory placement decided | **Yes** (`scripts/releng/`) |
| Snapshot consumption model defined | **Yes** |
| Validation / fail-closed lifecycle defined | **Yes** |
| Package manifest contract defined | **Yes** |
| Hashing authority clarified | **Yes** |
| REL-2B Windows handoff requirements stated | **Yes** |
| No builder / installer / signing code | **Yes** |

REL-2A is complete when the first platform builder is **architecturally unable** to accidentally become a second BUILD_GRAPH — before any wrapper code exists.
