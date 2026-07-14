# REL-2C.3.5 — Native Linux Packaging Validation

| Field | Value |
|-------|-------|
| **Program** | REL-2 — Platform Builders |
| **Phase** | REL-2C.3.5 — Native Linux Packaging Validation |
| **Status** | Complete (validation only) |
| **Date** | 2026-07-13 |
| **Constraint** | No architecture changes; no BUILD_GRAPH; no fabricated Linux shell |

---

## Environment

| Item | Value |
|------|-------|
| Host | Windows + **WSL2** |
| Distro | **Ubuntu 26.04 LTS** (Resolute Raccoon) |
| WSL version | **2** (default) |
| Kernel | `6.18.33.2-microsoft-standard-WSL2` |
| Architecture | `x86_64` |
| Graphical | **WSLg present** (`DISPLAY=:0`, `WAYLAND_DISPLAY=wayland-0`, `/mnt/wslg` populated) |
| FUSE | **Available** (`/dev/fuse`) |
| Python (WSL) | 3.14.4 |
| Poetry (WSL) | Not installed (used `python3` + `PYTHONPATH=.:scripts`) |

### appimagetool

| Item | Value |
|------|-------|
| Status | Installed non-destructively to `~/bin/appimagetool` |
| Version | continuous build (git `8c8c91f`), build 295, built 2025-12-04 |
| Type | ELF 64-bit static-pie (not a nested AppImage on this install) |

---

## Snapshot

| Field | Value |
|-------|-------|
| Snapshot ID | `521b03f25d9090f87f473383ba75f0862e7a8e1c4360b95a7b9414d02ec5d2c1` |
| Runtime certification | **PASS** |
| `desktop_shell` | `dist/artifacts/desktop/tauri/OraeAevara.exe` |
| Linux-runnable shell | **No** (Windows PE) |

---

## Packaging result

### Command (WSL)

```text
cd /mnt/c/Users/Omar/Code/OraeAevara
PYTHONPATH=.:scripts PATH="$HOME/bin:$PATH" \
  python3 scripts/build/build_linux_release.py \
  --snapshot-id 521b03f25d9090f87f473383ba75f0862e7a8e1c4360b95a7b9414d02ec5d2c1
```

### Outcome

| Check | Result |
|-------|--------|
| Snapshot load / Packaging Gate | Passed far enough to reach capability check |
| Platform Capability Gate | **Fired (correct)** |
| Exit code | **2** |
| New AppImage from this run | **Not created** |
| Manifest rewritten by this run | **No** |

### Capability Gate output

```text
ERROR: Platform Capability Gate: this certified snapshot cannot currently produce a Linux GUI package.
desktop_shell is not a Linux-runnable binary: .../OraeAevara.exe
Refusing to wrap Windows PE / non-ELF shells as an AppImage.
This is not snapshot corruption and not a BUILD_GRAPH failure.
```

This is an **expected success condition** for the current certified snapshot.

---

## Execution

| Item | Status |
|------|--------|
| Real AppImage produced this phase | **No** |
| Launch attempt | **N/A** — blocked by Platform Capability Gate |
| Blocking reason | Certified snapshot contains only Windows `desktop_shell`; no Linux ELF GUI binary exists for packaging |

Toolchain readiness notes (not exercised for package production this phase):

- `appimagetool` is installed and runnable in WSL
- FUSE is present
- WSLg display is available for a future launch rehearsal once a Linux shell exists

---

## Authority verification (this rehearsal)

Tree fingerprints **before == after** for this WSL run:

| Plane | Unchanged |
|-------|-----------|
| `dist/artifacts/` | **Yes** |
| `dist/runtime_bundle/` | **Yes** |
| `dist/runtime_certification/` | **Yes** |
| Production snapshot directory | **Yes** |
| BUILD_GRAPH invoked | **No** |
| Calendar / COSMOLOGY mutated | **No** |

Note: A leftover fixture AppImage/manifest from REL-2C.3 Path B may still exist under `dist/packages/linux/` / `dist/release/platforms/linux/`. This rehearsal did not overwrite them and did not treat them as certified production packages.

---

## Assessment

| Layer | Status |
|-------|--------|
| **Architecturally validated** | **Yes** — Capability Gate + consumer-only pipeline hold on real Linux/WSL |
| **Toolchain validated** | **Partial** — `appimagetool` installable and executable; full AppImage compile not exercised against a Linux shell |
| **Runtime validated** | **No** — no real AppImage to launch |

### Production-complete?

**Not yet.** REL-2C packaging cannot become a production release target until **BUILD_GRAPH emits a Linux-runnable `desktop_shell`** (or equivalent certified Linux GUI artifact) that a new Release Snapshot can pin. That is **BUILD_GRAPH / desktop platform work**, not REL-2 redesign.

Scientific behavior remains byte-for-byte identical (no science rebuild).

---

## Files created

| File | Role |
|------|------|
| `docs/development/REL_2C35_NATIVE_LINUX_PACKAGING_VALIDATION.md` | This report |
| `dist/ci/rel2c35_wsl_validate.sh` | Rehearsal helper script (non-architecture) |

## Files modified

**None** (architecture / BUILD_GRAPH / science / `releng/common` unchanged).

## Provenance chain preserved

| Asset | Status |
|-------|--------|
| Runtime | **UNCHANGED** |
| Bundle | **UNCHANGED** |
| Calendar | **UNCHANGED** |
| COSMOLOGY | **UNCHANGED** |
| BUILD_GRAPH | **UNCHANGED** |
| Snapshot schema / evidence schema | **UNCHANGED** |

## Deviations from REL-2C architecture

**None.** Gate behavior matches REL-2C.1 / REL-2C.2 / REL-2C.3.

## Remaining work before REL-2C production-complete

1. **BUILD_GRAPH**: produce Linux desktop shell artifact under certified outputs  
2. **Snapshotter**: pin that Linux shell in a new Release Snapshot  
3. **REL-2C packaging rehearsal**: real `appimagetool` AppImage + SHA256/manifest  
4. **Runtime rehearsal**: launch AppImage under WSLg/native Linux; document deps  
5. Optional later: **REL-2C.4 Flatpak** (still same staging model)
