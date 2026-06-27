# Orae Aevara — Application Icon (Phase 20.1)

JWST-inspired stellar diffraction motif: six primary spikes on a near-black field with warm gold-white luminosity.

## Master & exports

| File | Size | Use |
|------|------|-----|
| `icon.png` | 1024×1024 | Expo app icon (iOS/Android store) |
| `icon-transparent.png` | 1024×1024 | Transparent master |
| `icon-32.png` … `icon-512.png` | Multi | Size verification / manual export |
| `favicon.png` | 48×48 | Web favicon |
| `splash-icon.png` | 76×76 | Splash screen (Expo config) |

## Android adaptive icon

| File | Role |
|------|------|
| `android-icon-foreground.png` | Foreground layer (transparent, safe-zone centered star) |
| `android-icon-background.png` | Solid `#040406` background |
| `android-icon-monochrome.png` | Themed/monochrome layer |

`app.json` → `android.adaptiveIcon.backgroundColor`: `#040406`

## Regenerate

```bash
poetry run python scripts/generate_orae_aevara_icon.py
```

Requires: `pillow`, `numpy` (installed in project venv).

## Design notes

- Six spikes at 30° intervals (JWST hexagonal mirror pattern)
- No text, telescope, or zodiac imagery
- Scientific / observatory aesthetic for Orae Aevara v1
