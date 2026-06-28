# AppImage icon

At build time, `scripts/build_linux_appimage.py` copies the application icon from:

`AstroApp/assets/images/icon.png`

into the AppDir as `oraeaevara.png` and under `usr/share/icons/hicolor/256x256/apps/`.

No separate binary is stored in this directory to avoid duplication.
