# Orae Aevara — Linux Installation Guide

**Product version:** v1.0.1  
**Platforms:** Linux x86_64 (AppImage, Flatpak, developer source)

Orae Aevara on Linux runs the **same certified v1.0.1 runtime** as Windows: FastAPI backend, static Observatory/Calendar UI, and frozen `calendar_v1-1-1` artifact.

---

## AppImage (portable)

### Requirements

- Modern x86_64 Linux distribution (glibc 2.31+ recommended)
- FUSE or `libfuse2` (for AppImage mount) on some distributions
- Local loopback access to `127.0.0.1:8000`

### Install / run

1. Download `OraeAevara-v1.0.1-x86_64.AppImage`
2. Make executable:

   ```bash
   chmod +x OraeAevara-v1.0.1-x86_64.AppImage
   ```

3. Run:

   ```bash
   ./OraeAevara-v1.0.1-x86_64.AppImage
   ```

4. Your browser opens the Observatory at `http://127.0.0.1:8000/observatory`

No system installation required. The AppImage can live anywhere on disk.

### Stop

Press `Ctrl+C` in the terminal, or close the launcher window.

---

## Flatpak

### Requirements

- Flatpak installed (`flatpak --version`)
- Flathub configured (for runtime dependencies)

### Install from bundle (local build / release artifact)

```bash
flatpak install --user ./org.oraeaevara.OraeAevara.flatpak
```

### Run

```bash
flatpak run org.oraeaevara.OraeAevara
```

Or launch **Orae Aevara** from your desktop application menu.

### Update

When a new Flatpak bundle is published:

```bash
flatpak install --user ./org.oraeaevara.OraeAevara.flatpak
```

Future releases may also publish to a Flatpak remote.

### Remove

```bash
flatpak uninstall org.oraeaevara.OraeAevara
```

---

## Developer install (from source)

### Requirements

- Python 3.10+
- Poetry 1.2+
- Node.js 18+ (only if rebuilding the static UI)

### Setup

```bash
git clone <repository-url>
cd OraeAevara
poetry install --with api
poetry run python scripts/orae_aevara_launcher.py validate
```

### Launch

```bash
./start_orae_aevara.sh
```

### Stop

```bash
./stop_orae_aevara.sh
```

---

## Bundled Linux package (maintainer layout)

Maintainer builds produce a self-contained tree at `dist/OraeAevara_linux/` with a bundled Python venv (no Poetry at runtime):

```bash
./OraeAevara.sh
```

Stop:

```bash
./stop_orae_aevara_packaged.sh
```

---

## Troubleshooting

### Port 8000 already in use

Another application is using port 8000. Stop it or run `./stop_orae_aevara.sh` first.

### AppImage does not start (FUSE)

Install FUSE support for your distribution, for example:

```bash
# Debian/Ubuntu
sudo apt install libfuse2

# Fedora
sudo dnf install fuse
```

Or extract and run without FUSE:

```bash
./OraeAevara-v1.0.1-x86_64.AppImage --appimage-extract
./squashfs-root/AppRun
```

### Flatpak: browser does not open

Open manually: http://127.0.0.1:8000/observatory

Ensure Flatpak has network permission (included in the manifest).

### Static frontend missing (developer)

```bash
cd AstroApp && npm install && cd ..
poetry run python scripts/build_static_frontend.py
```

### Validation fails

```bash
poetry run python scripts/orae_aevara_launcher.py validate
```

Check that `CALENDAR/models/artifacts/calendar_v1-1-1/` exists and `frontend/dist/` is present.

---

## Related documents

- [ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md](ORAE_AEVARA_PHASE23_LINUX_DISTRIBUTION.md)
- [README_FIRST_RUN.md](../README_FIRST_RUN.md)
- [ORAE_AEVARA_v1_0_1_RELEASE.md](ORAE_AEVARA_v1_0_1_RELEASE.md)
