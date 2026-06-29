# Orae Aevara — Release Toolchain Setup (Multi-Platform)

**Purpose:** Install build-host compilers, SDKs, and CLIs required for sealed release artifacts.  
**Scope:** Toolchain setup and version verification only.

---

## Critical boundary (read first)

### Allowed during toolchain setup

- Installing compilers, SDKs, and build tools
- Setting `PATH` and environment variables
- Running **version checks** (`scripts/verify_release_toolchain.py`)

### Not allowed until explicitly instructed

| Forbidden | Reason |
| --- | --- |
| `scripts/ci_release_gate.py --sealed-build` | Triggers certification |
| `scripts/github_release_publish.py` | Publish pipeline |
| `gh release create` | Creates GitHub release |
| `scripts/build_release_all.py` | Full release build |
| `scripts/build_windows_installer.py` | Installer build |
| `scripts/build_linux_release.py` | AppImage / Flatpak build |
| `eas login` / `gh auth login` | External auth (later phase) |

Engineering correctness (27C–27D) is complete; toolchain installation is **host preparation**, not publication.

---

## Identity references (authorship)

| Role | Value |
| --- | --- |
| GitHub username (future publish) | `looprooter` |
| Git commit author | `rootlooper <rootlooper@proton.me>` |
| Poetry package author | `Owen Archaea` |

Do not run GitHub or EAS login until publish phase is authorized.

---

## Recommended installation order

### Phase A — Core (all platforms)

| Tool | Install | Verify |
| --- | --- | --- |
| Python 3.10+ (3.11 recommended) | [python.org](https://www.python.org/downloads/) | `python --version` |
| Poetry | `pip install poetry` | `poetry --version` |
| Node.js LTS (18+ or 20+) | [nodejs.org](https://nodejs.org/) | `node -v` / `npm -v` |
| Git | OS package manager | `git --version` |
| Rust | [rustup.rs](https://rustup.rs/) | `cargo --version` / `rustc --version` |

After Phase A:

```bash
poetry install --with wasm --with api   # optional groups for dev + wasmtime
cd AstroApp && npm install
cd tauri && npm install
```

### Phase B — Platform tools

Install only what matches your build host(s). Sealed release ideally uses:

- **Windows host** → Windows installer (Inno Setup) + Tauri
- **Linux host** → AppImage / Flatpak + Tauri
- **macOS host** → Tauri macOS + iOS (Xcode / EAS)

---

## 1. Windows toolchain

### Required

| Tool | Notes |
| --- | --- |
| Python + Poetry | Project root; wasmtime via `poetry install --with wasm` |
| Node.js LTS | Expo static export + Tauri frontend |
| Rust (`rustup-init`) | Tauri desktop shell |
| **Inno Setup 6** | **Critical** for `OraeAevara_Setup.exe` |

**Inno Setup:** [jrsoftware.org/isinfo.php](https://jrsoftware.org/isinfo.php)

Ensure `ISCC.exe` is on `PATH`, typically:

```text
C:\Program Files (x86)\Inno Setup 6\ISCC.exe
```

### Optional (later publish)

```powershell
winget install GitHub.cli
# gh auth login   — DO NOT RUN until publish phase
```

### Verify (safe)

```powershell
python scripts/verify_release_toolchain.py
```

---

## 2. Linux toolchain

### System packages

```bash
sudo apt update
sudo apt install -y build-essential curl file git
```

### AppImage

```bash
sudo apt install appimagetool
# or AppImageKit from official releases if distro package unavailable
```

### Flatpak (optional; repo supports it)

```bash
sudo apt install flatpak flatpak-builder
```

### Core stack

Same as Windows: `rustup`, Node LTS, Python + Poetry.

---

## 3. Android toolchain (Expo / EAS)

### Required

```bash
npm install -g expo eas-cli
# eas login   — DO NOT RUN until mobile publish phase
```

### Optional local builds

- Android Studio + Android SDK + platform-tools
- OpenJDK 17+

Environment:

```bash
export ANDROID_HOME=$HOME/Android/Sdk
export PATH=$PATH:$ANDROID_HOME/platform-tools
```

Build script supports `--allow-missing-eas` for CI hosts without EAS output.

---

## 4. iOS toolchain

**Requires macOS.** Cannot build signed iOS artifacts on Windows/Linux alone.

| Tool | Notes |
| --- | --- |
| Xcode (App Store) | Latest stable |
| Command Line Tools | `xcode-select --install` |
| CocoaPods | `sudo gem install cocoapods` |
| EAS CLI | `npm install -g eas-cli` |

Apple Developer Program enrollment is required for device/App Store distribution — **later stage**, not toolchain setup.

---

## 5. macOS + Tauri toolchain

| Tool | Install |
| --- | --- |
| Rust | `rustup-init` |
| Xcode | Same as iOS |
| Homebrew deps | `brew install pkg-config openssl` |

Tauri macOS builds require Xcode for signing. Linux hosts use different WebKit deps (`webkit2gtk`); not applicable on macOS.

---

## Phase C — Verification only (no build)

Run the safe audit script:

```bash
python scripts/verify_release_toolchain.py
```

Optional strict mode (exit non-zero if host-required tools missing):

```bash
python scripts/verify_release_toolchain.py --strict
```

This script **never** invokes release builds, certification, or publish commands.

---

## What toolchain setup unlocks

Once Phase A + platform tools are installed:

| Capability | Host |
| --- | --- |
| Windows Inno Setup installer | Windows + ISCC |
| Linux AppImage / Flatpak | Linux + appimagetool |
| Tauri desktop bundle | Windows / Linux / macOS + Rust |
| Android APK/AAB (EAS) | Any + EAS credentials |
| iOS IPA (EAS / Xcode) | macOS only |
| Sealed pipeline (`--sealed-build`) | Full multi-platform CI host |

---

## Next step (when ready)

**First Safe Sealed Build Dry Run (Multi-Platform)** — verifies pipeline integrity without publish or certification override. Use after `verify_release_toolchain.py` passes on your build host.

---

## Related documents

- [ORAE_AEVARA_BUILD_PIPELINE.md](ORAE_AEVARA_BUILD_PIPELINE.md)
- [ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md](ORAE_AEVARA_PUBLIC_RELEASE_CHECKLIST.md)
- [REPOSITORY_CONSTITUTION.md](REPOSITORY_CONSTITUTION.md) §12 — release publication boundary
