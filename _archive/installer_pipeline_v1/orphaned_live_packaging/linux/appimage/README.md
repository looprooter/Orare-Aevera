# AppImage icon and build entrypoints

At build time, `scripts/build_linux_appimage.py` copies the application icon from:

`AstroApp/assets/images/icon.png`

into the AppDir as `oraeaevara.png` and under `usr/share/icons/hicolor/256x256/apps/`.

## Canonical build path

```
scripts/build_linux_release.py
  → scripts/build_linux_appimage.py
  → packaging/build/build_linux_appimage.sh   (optional shell wrapper)
```

The duplicate wrapper `build_appimage.sh` was archived to `legacy/tools/packaging/`.
