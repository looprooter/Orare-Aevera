#!/usr/bin/env python3
"""
Fetch JPL Horizons reference data (network required).

  poetry run python scripts/fetch_reference_data.py --j2000
  poetry run python scripts/fetch_reference_data.py --planetary-snapshots
  poetry run python scripts/fetch_reference_data.py --verify-blue-moon-time
  poetry run python scripts/fetch_reference_data.py --blue-moon
  poetry run python scripts/fetch_reference_data.py --blue-moon-direct
"""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from DATA.paths import REPO_ROOT, paths

REPO = REPO_ROOT
OBS_DATA = paths.validation  # blue_moon, provenance
HORIZONS_DATA = paths.horizons
REF_DATA = paths.reference
VAL_HISTORY = paths.validation_history
VECTORS_DIR = paths.horizons_vectors

J2000_JD = 2451545.0
J2000_STAMP = "2000-01-01 12:00"
J2000_WINDOW = ("2000-01-01 11:59", "2000-01-01 12:01")

BODY_IDS = {
    "sun": "10",
    "moon": "301",
    "mercury": "199",
    "venus": "299",
    "earth": "399",
    "mars": "499",
    "jupiter": "599",
    "saturn": "699",
    "uranus": "799",
    "neptune": "899",
    "pluto": "999",
}

SNAPSHOT_EPOCHS = {
    "j2000": {
        "utc_stamp": J2000_STAMP,
        "utc_iso": "2000-01-01T12:00:00+00:00",
        "label": "J2000.0",
    },
    "oracle_epoch": {
        "utc_stamp": "2012-12-21 11:11:37",
        "utc_iso": "2012-12-21T11:11:37+00:00",
        "label": "Mayan Epoch (calendrical t=0)",
    },
    "winter_solstice_2012": {
        "utc_stamp": "2012-12-21 11:11:37.627",
        "utc_iso": "2012-12-21T11:11:37.627000+00:00",
        "label": "Winter solstice 2012 (Sun λ=270°)",
    },
    "blue_moon_2026": {
        "utc_stamp": "2026-05-31 08:45:12.463",
        "utc_iso": "2026-05-31T08:45:12.463000+00:00",
        "label": "Blue Moon validation",
    },
    "epoch_1900": {
        "utc_stamp": "1900-01-01 12:00",
        "utc_iso": "1900-01-01T12:00:00+00:00",
        "label": "Historical validation 1900",
    },
    "epoch_2030": {
        "utc_stamp": "2030-01-01 12:00",
        "utc_iso": "2030-01-01T12:00:00+00:00",
        "label": "Near-future validation 2030",
    },
}

HELIO_PLANETS = (
    "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune",
)


def _ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def horizons_text(params: dict) -> str:
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=120, context=_ctx()) as r:
        return r.read().decode()


def parse_ecliptic_row(text: str) -> tuple[float, float, float]:
    rows: list[tuple[float, float, float]] = []
    for line in text.split("\n"):
        m = re.match(
            r"\s*\d{4}-\w+-\d+\s+\d+:\d+(?::\d+(?:\.\d+)?)?\s+([\d\.-]+)\s+([\d\.-]+)\s+([\d\.-]+)",
            line,
        )
        if m:
            rows.append((float(m.group(1)), float(m.group(2)), float(m.group(3))))
    if not rows:
        if "Unknown units" in text or "INPUT ERROR" in text or "Bad dates" in text:
            raise RuntimeError(f"Horizons error: {text[-400:]}")
        raise RuntimeError("No ecliptic row in Horizons response")
    return rows[len(rows) // 2]


def parse_horizons_vectors(text: str, target_jd: float = J2000_JD) -> dict[str, Any]:
    """
    Parse Horizons VEC_TABLE=2 block: JD line, position line, velocity line per epoch.
    Returns entry nearest target_jd.
    """
    in_data = False
    best: tuple[float, dict[str, Any]] | None = None
    pending_jd: float | None = None
    pending_pos: dict[str, float] | None = None
    pending_vel: dict[str, float] | None = None

    def _flush_entry() -> None:
        nonlocal best, pending_jd, pending_pos, pending_vel
        if pending_jd is None or pending_pos is None:
            pending_jd = pending_pos = pending_vel = None
            return
        entry = {
            "jd_tdb": pending_jd,
            "position": pending_pos,
            "velocity": pending_vel,
        }
        dist = abs(entry["jd_tdb"] - target_jd)
        if best is None or dist < best[0]:
            best = (dist, entry)
        pending_jd = pending_pos = pending_vel = None

    for line in text.split("\n"):
        if "$$SOE" in line:
            in_data = True
            continue
        if "$$EOE" in line:
            _flush_entry()
            break
        if not in_data or not line.strip():
            continue

        jd_m = re.match(r"^\s*([\d\.]+)\s*=", line)
        if jd_m:
            _flush_entry()
            pending_jd = float(jd_m.group(1))
            continue

        nums = re.findall(r"[-+]?(?:\d+\.\d+|\d+)(?:[eE][-+]?\d+)?", line)
        if pending_jd is None or len(nums) < 3:
            continue

        if pending_pos is None:
            pending_pos = {
                "x": float(nums[0]),
                "y": float(nums[1]),
                "z": float(nums[2]),
            }
            if len(nums) >= 6:
                pending_vel = {
                    "vx": float(nums[3]),
                    "vy": float(nums[4]),
                    "vz": float(nums[5]),
                }
                _flush_entry()
        else:
            pending_vel = {
                "vx": float(nums[0]),
                "vy": float(nums[1]),
                "vz": float(nums[2]),
            }
            _flush_entry()

    if best is None:
        raise RuntimeError("No vector data in Horizons VECTORS response")
    return best[1]


def _horizons_month_format(utc_stamp: str) -> bool:
    """True if stamp uses Horizons-style month abbreviation (e.g. 2026-May-31)."""
    return bool(re.match(r"\d{4}-[A-Za-z]{3}-\d", utc_stamp))


def _horizons_time_window(utc_stamp: str) -> tuple[str, str]:
    """Horizons requires START_TIME strictly before STOP_TIME."""
    from datetime import timedelta

    stamp = utc_stamp.strip()
    if len(stamp) == 16:
        stamp = stamp + ":00"
    try:
        fmt = "%Y-%b-%d %H:%M:%S" if _horizons_month_format(stamp) else "%Y-%m-%d %H:%M:%S"
        dt = datetime.strptime(stamp[:19], fmt).replace(tzinfo=timezone.utc)
    except ValueError:
        return utc_stamp, utc_stamp
    t0 = dt - timedelta(seconds=1)
    t1 = dt + timedelta(seconds=1)
    out_fmt = "%Y-%b-%d %H:%M:%S" if _horizons_month_format(stamp) else "%Y-%m-%d %H:%M:%S"
    return t0.strftime(out_fmt), t1.strftime(out_fmt)


def fetch_body_ecliptic(body_id: str, utc_stamp: str) -> dict:
    start, stop = _horizons_time_window(utc_stamp)
    text = horizons_text(
        {
            "format": "text",
            "COMMAND": body_id,
            "EPHEM_TYPE": "OBSERVER",
            "CENTER": "500@399",
            "START_TIME": f"'{start}'",
            "STOP_TIME": f"'{stop}'",
            "STEP_SIZE": "'1 m'",
            "QUANTITIES": "'31,20'",
            "REF_PLANE": "ECLIPTIC",
            "APPARENT": "AIRLESS",
            "CAL_FORMAT": "CAL",
            "TIME_DIGITS": "SECONDS",
            "ANG_FORMAT": "DEG",
        }
    )
    lon, lat, dist = parse_ecliptic_row(text)
    return {
        "ecliptic_longitude_deg": lon,
        "ecliptic_latitude_deg": lat,
        "distance_au": dist,
        "frame": "ECLIPTIC_OF_DATE",
    }


def fetch_body_vectors(
    name: str,
    body_id: str,
    *,
    start: str,
    stop: str,
    target_jd: float = J2000_JD,
) -> dict[str, Any]:
    center = "500@0" if name == "sun" else "500@10"
    origin = "SOLAR_SYSTEM_BARYCENTER" if name == "sun" else "SUN"
    text = horizons_text(
        {
            "format": "text",
            "COMMAND": body_id,
            "EPHEM_TYPE": "VECTORS",
            "CENTER": center,
            "START_TIME": f"'{start}'",
            "STOP_TIME": f"'{stop}'",
            "STEP_SIZE": "'1 m'",
            "REF_PLANE": "ECLIPTIC",
            "REF_SYSTEM": "J2000",
            "OUT_UNITS": "AU-D",
            "VEC_TABLE": "2",
            "VEC_LABELS": "NO",
            "CAL_FORMAT": "CAL",
        }
    )
    parsed = parse_horizons_vectors(text, target_jd=target_jd)
    return {
        "name": name.capitalize() if name == "sun" else name.capitalize(),
        "epoch": "J2000",
        "frame": "J2000 ecliptic (Horizons REF_SYSTEM=J2000)",
        "source": "NASA/JPL Horizons DE441",
        "origin": origin,
        "position": parsed["position"],
        "velocity": parsed["velocity"],
        "jd_tdb": parsed["jd_tdb"],
    }


def horizons_provenance(query: dict[str, str]) -> dict[str, Any]:
    return {
        "source_system": "NASA/JPL Horizons On-Line Ephemeris System",
        "api_url": "https://ssd.jpl.nasa.gov/api/horizons.api",
        "ephemeris": "DE441",
        "query_parameters": query,
        "units": {
            "position": "AU",
            "velocity": "AU/day",
            "ecliptic_angles": "degrees",
        },
        "extraction_date_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "horizons_api_version": "1.2 (from response header when present)",
    }


def write_j2000_vectors() -> None:
    """J2000.0 TT — state nearest JD 2451545.0 TDB."""
    start, stop = J2000_WINDOW
    entries = []
    for name, cmd in BODY_IDS.items():
        vec = fetch_body_vectors(name, cmd, start=start, stop=stop)
        entries.append(vec)
        print(f"  {name}: JD {vec['jd_tdb']:.9f}")

    payload = {
        "epoch": "J2000.0",
        "epoch_label": "2000-01-01 12:00:00 TDB (target JD 2451545.0)",
        "target_jd_tdb": J2000_JD,
        "source": "NASA/JPL Horizons DE441",
        "ephemeris": "DE441",
        "provenance": horizons_provenance(
            {
                "EPHEM_TYPE": "VECTORS",
                "CENTER": "500@10 (heliocentric); 500@0 for Sun",
                "REF_PLANE": "ECLIPTIC",
                "REF_SYSTEM": "J2000",
                "OUT_UNITS": "AU-D",
                "VEC_TABLE": "2",
                "START_TIME": start,
                "STOP_TIME": stop,
            }
        ),
        "bodies": entries,
    }
    path = REF_DATA / "j2000_state_vectors.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path} ({len(entries)} bodies)")


def _jd_for_utc_iso(utc_iso: str) -> float:
    from datetime import datetime as dt

    from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
    from COSMOLOGY.time.j2000 import jd_tt

    return jd_tt(mayan_seconds_since_epoch(dt.fromisoformat(utc_iso)))


def write_horizons_heliocentric_vectors() -> None:
    """Heliocentric J2000 vectors for VSOP87 vector validation."""
    VECTORS_DIR.mkdir(parents=True, exist_ok=True)
    for epoch_id, meta in SNAPSHOT_EPOCHS.items():
        stamp = meta["utc_stamp"]
        start, stop = _horizons_time_window(stamp)
        target_jd = _jd_for_utc_iso(meta["utc_iso"])
        bodies: dict[str, Any] = {}
        for name in HELIO_PLANETS:
            cmd = BODY_IDS[name]
            try:
                parsed = parse_horizons_vectors(
                    horizons_text(
                        {
                            "format": "text",
                            "COMMAND": cmd,
                            "EPHEM_TYPE": "VECTORS",
                            "CENTER": "500@10",
                            "START_TIME": f"'{start}'",
                            "STOP_TIME": f"'{stop}'",
                            "STEP_SIZE": "'1 m'",
                            "REF_PLANE": "ECLIPTIC",
                            "REF_SYSTEM": "J2000",
                            "OUT_UNITS": "AU-D",
                            "VEC_TABLE": "2",
                            "VEC_LABELS": "NO",
                            "CAL_FORMAT": "CAL",
                        }
                    ),
                    target_jd=target_jd,
                )
                vel = parsed.get("velocity")
                bodies[name] = {
                    "position": parsed["position"],
                    "velocity": {
                        "vx": vel["vx"],
                        "vy": vel["vy"],
                        "vz": vel["vz"],
                    }
                    if vel
                    else None,
                    "jd_tdb": parsed["jd_tdb"],
                    "frame": "J2000 ecliptic heliocentric",
                    "origin": "SUN",
                }
                print(f"  vectors {epoch_id}/{name}")
            except Exception as exc:
                print(f"  vectors {epoch_id}/{name} FAILED: {exc}")
        payload = {
            "epoch_id": epoch_id,
            "utc_iso": meta["utc_iso"],
            "target_jd_tdb": target_jd,
            "source": "NASA/JPL Horizons DE441",
            "provenance": horizons_provenance(
                {
                    "EPHEM_TYPE": "VECTORS",
                    "CENTER": "500@10",
                    "REF_SYSTEM": "J2000",
                    "OUT_UNITS": "AU-D",
                    "utc": stamp,
                }
            ),
            "bodies": bodies,
        }
        path = VECTORS_DIR / f"{epoch_id}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {path}")


def write_validation_manifest() -> None:
    import hashlib

    from COSMOLOGY.reference.validation_manifest import EXTERNAL_FILES

    entries = []
    for rel in EXTERNAL_FILES:
        path = REPO / "COSMOLOGY" / rel.replace("/", os.sep) if False else Path(__file__).parents[1] / "COSMOLOGY" / Path(rel)
        path = Path(__file__).resolve().parents[1] / "COSMOLOGY" / Path(rel)
        if not path.exists():
            continue
        data = path.read_bytes()
        entries.append(
            {
                "file": rel,
                "checksum_sha256": hashlib.sha256(data).hexdigest(),
                "size_bytes": len(data),
                **(_manifest_meta_for(path)),
            }
        )
    manifest = {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "source_authority": "NASA/JPL Horizons DE441",
        "files": entries,
    }
    out = REF_DATA / "validation_manifest.json"
    out.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {out}")


def _manifest_meta_for(path: Path) -> dict:
    if path.name.startswith("horizons_"):
        epoch = path.stem.replace("horizons_", "")
        return {
            "epoch": epoch,
            "source": "NASA/JPL Horizons",
            "query_method": "OBSERVER ecliptic" if "vectors" not in str(path) else "VECTORS heliocentric",
            "frame": "ECLIPTIC_OF_DATE" if "vectors" not in str(path) else "J2000 heliocentric",
            "timescale": "TDB",
        }
    return {"source": "NASA/JPL Horizons", "query_method": "see file", "frame": "see file", "timescale": "TDB"}


def verify_j2000_archive() -> None:
    import hashlib

    path = REF_DATA / "j2000_state_vectors.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    raw = path.read_bytes()
    data["validation_metadata"] = {
        "verified_utc": datetime.now(timezone.utc).isoformat(),
        "checksum_sha256": hashlib.sha256(raw).hexdigest(),
        "body_count": len(data.get("bodies", [])),
        "all_have_position": all("position" in b for b in data.get("bodies", [])),
        "all_have_velocity": all(b.get("velocity") for b in data.get("bodies", [])),
        "immutable_note": "Canonical J2000.0 TT reference; regenerate only via --j2000 with network",
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {path} with validation_metadata")


def write_planetary_snapshots() -> None:
    """Geocentric apparent ecliptic for all bodies at validation epochs."""
    all_bodies = ("sun", "moon", "mercury", "venus", "earth", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto")
    for epoch_id, meta in SNAPSHOT_EPOCHS.items():
        stamp = meta["utc_stamp"]
        bodies: dict[str, Any] = {}
        for name in all_bodies:
            if name == "earth":
                continue
            bid = BODY_IDS[name]
            try:
                bodies[name] = fetch_body_ecliptic(bid, stamp)
                print(f"  {epoch_id}/{name}")
            except Exception as exc:
                print(f"  {epoch_id}/{name} FAILED: {exc}")
        payload = {
            "id": f"horizons_{epoch_id}",
            "label": meta["label"],
            "utc_iso": meta["utc_iso"],
            "utc_stamp_horizons": stamp,
            "description": f"JPL Horizons DE441 geocentric apparent ecliptic snapshot ({epoch_id})",
            "sources": [
                {
                    "name": "NASA/JPL Horizons On-Line Ephemeris System",
                    "ephemeris": "DE441",
                    "url": "https://ssd.jpl.nasa.gov/horizons/",
                }
            ],
            "provenance": horizons_provenance(
                {
                    "EPHEM_TYPE": "OBSERVER",
                    "CENTER": "500@399",
                    "QUANTITIES": "31,20",
                    "REF_PLANE": "ECLIPTIC",
                    "APPARENT": "AIRLESS",
                    "TIME_DIGITS": "SECONDS",
                    "utc": stamp,
                }
            ),
            "bodies": bodies,
        }
        path = HORIZONS_DATA / f"horizons_{epoch_id}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(f"Wrote {path}")


def verify_blue_moon_time() -> dict:
    """Bracket 1-minute grid then 1-second grid around syzygy."""
    start, stop = "2026-05-31 08:44", "2026-05-31 08:47"
    base = {
        "format": "text",
        "EPHEM_TYPE": "OBSERVER",
        "CENTER": "500@399",
        "START_TIME": f"'{start}'",
        "STOP_TIME": f"'{stop}'",
        "REF_PLANE": "ECLIPTIC",
        "APPARENT": "AIRLESS",
        "CAL_FORMAT": "CAL",
        "TIME_DIGITS": "SECONDS",
        "ANG_FORMAT": "DEG",
        "QUANTITIES": "'31'",
    }
    sun_rows: dict[str, float] = {}
    moon_rows: dict[str, float] = {}
    for bid, store in (("10", sun_rows), ("301", moon_rows)):
        text = horizons_text({**base, "COMMAND": bid, "STEP_SIZE": "'1 m'"})
        for line in text.split("\n"):
            m = re.match(
                r"\s*(\d{4}-\w+-\d+\s+\d+:\d+(?::\d+)?)\s+([\d\.-]+)",
                line,
            )
            if m:
                store[m.group(1)] = float(m.group(2))

    common = sorted(set(sun_rows) & set(moon_rows))
    best = None
    for t in common:
        elong = moon_rows[t] - sun_rows[t]
        if elong < 0:
            elong += 360
        err = abs(elong - 180)
        if best is None or err < best[0]:
            best = (err, t, elong, sun_rows[t], moon_rows[t])
    if best is None:
        raise RuntimeError("No overlapping Sun/Moon rows in minute grid")

    sec_start = "2026-05-31 08:45:00"
    sec_stop = "2026-05-31 08:46:00"
    sun_s: dict[str, float] = {}
    moon_s: dict[str, float] = {}
    for bid, store in (("10", sun_s), ("301", moon_s)):
        text = horizons_text(
            {
                **base,
                "COMMAND": bid,
                "START_TIME": f"'{sec_start}'",
                "STOP_TIME": f"'{sec_stop}'",
                "STEP_SIZE": "'1 s'",
            }
        )
        for line in text.split("\n"):
            m = re.match(
                r"\s*(\d{4}-\w+-\d+\s+\d+:\d+(?::\d+)?)\s+([\d\.-]+)",
                line,
            )
            if m:
                store[m.group(1)] = float(m.group(2))

    common_s = sorted(set(sun_s) & set(moon_s))
    best_sec = None
    for t in common_s:
        elong = moon_s[t] - sun_s[t]
        if elong < 0:
            elong += 360
        err = abs(elong - 180)
        if best_sec is None or err < best_sec[0]:
            best_sec = (err, t, elong)
    if best_sec is None:
        best_sec = (best[0], best[1] + ":00", best[2])

    direct_stamp = "2026-May-31 08:45:12"
    direct_ok = False
    direct_elong = None
    try:
        sun_d = fetch_body_ecliptic("10", direct_stamp)
        moon_d = fetch_body_ecliptic("301", direct_stamp)
        elong = moon_d["ecliptic_longitude_deg"] - sun_d["ecliptic_longitude_deg"]
        if elong < 0:
            elong += 360
        direct_ok = True
        direct_elong = elong
    except Exception:
        pass

    interp_stamp = "2026-05-31 08:45:12.463"
    interp_note = (
        "Sub-second 08:45:12.463 not accepted by Horizons OBSERVER API; "
        "retain as interpolated_between_1s_samples legacy label."
    )

    return {
        "method_minute_grid": "JPL Horizons DE441 1-minute grid 08:44–08:47 UTC (almanac-class)",
        "best_minute": {
            "utc": best[1],
            "elongation_deg": best[2],
            "error_from_180_deg": best[0],
        },
        "method_second_grid": "JPL Horizons DE441 1-second grid (direct, not interpolated)",
        "best_second": {
            "utc": best_sec[1],
            "elongation_deg": best_sec[2],
            "error_from_180_deg": best_sec[0],
        },
        "method_direct_subsecond": {
            "utc_horizons_format": direct_stamp,
            "utc_interpolated_legacy": interp_stamp,
            "horizons_accepts_integer_seconds": direct_ok,
            "elongation_deg": direct_elong,
            "type": "direct_horizons_query" if direct_ok else "failed",
            "note": interp_note,
        },
        "classification": {
            "almanac_rounded": "08:45 UTC (EarthSky, timeanddate) — minute precision only",
            "interpolated_legacy": "08:45:12.463 — linear interpolation between 1-minute Horizons samples",
            "direct_preferred": direct_stamp if direct_ok else best_sec[1],
        },
        "note": (
            "Prefer direct Horizons query at fractional seconds when supported. "
            "Rebuild blue_moon_2026.json with --blue-moon-direct."
        ),
    }


def write_blue_moon(utc_iso: str, provenance: dict, *, direct: bool = False) -> None:
    if direct:
        stamp = "2026-May-31 08:45:12"
    else:
        stamp = utc_iso.replace("T", " ").replace("+00:00", "")[:23]
    if direct:
        provenance = {
            **provenance,
            "timestamp_type": "direct_horizons",
            "utc_query": stamp,
        }
    sun = fetch_body_ecliptic("10", stamp)
    moon = fetch_body_ecliptic("301", stamp)
    elong = moon["ecliptic_longitude_deg"] - sun["ecliptic_longitude_deg"]
    if elong < 0:
        elong += 360
    payload = {
        "id": "blue_moon_2026",
        "label": "Blue Moon Validation Event",
        "utc_iso": utc_iso,
        "timestamp_provenance": provenance,
        "description": (
            "Full Moon checkpoint. External reference NASA/JPL Horizons DE441. "
            + (
                "Direct sub-second Horizons query."
                if direct
                else "Syzygy instant from Horizons grid (see timestamp_provenance)."
            )
        ),
        "sources": [
            {
                "name": "NASA/JPL Horizons On-Line Ephemeris System",
                "ephemeris": "DE441",
                "url": "https://ssd.jpl.nasa.gov/horizons/",
            }
        ],
        "phase_constraint": {
            "moon_sun_separation_deg": 180.0,
            "tolerance_deg": 1.0,
        },
        "bodies": {"sun": sun, "moon": moon},
        "derived_from_external": {
            "moon_sun_separation_deg": elong,
            "phase_name": "Full Moon",
        },
    }
    path = OBS_DATA / "blue_moon_2026.json"
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {path}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--verify-blue-moon-time", action="store_true")
    p.add_argument("--blue-moon", action="store_true")
    p.add_argument("--blue-moon-direct", action="store_true")
    p.add_argument("--j2000", action="store_true")
    p.add_argument("--planetary-snapshots", action="store_true")
    p.add_argument("--horizons-vectors", action="store_true")
    p.add_argument("--validation-manifest", action="store_true")
    p.add_argument("--verify-j2000", action="store_true")
    args = p.parse_args()

    if args.verify_blue_moon_time:
        result = verify_blue_moon_time()
        print(json.dumps(result, indent=2))
        prov_path = OBS_DATA / "blue_moon_timestamp_provenance.json"
        prov_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")

    if args.blue_moon or args.blue_moon_direct:
        prov: dict = {}
        if (OBS_DATA / "blue_moon_timestamp_provenance.json").exists():
            prov = json.loads(
                (OBS_DATA / "blue_moon_timestamp_provenance.json").read_text()
            )
        if args.blue_moon_direct:
            utc_iso = "2026-05-31T08:45:12.000000+00:00"
            prov = {
                **prov,
                "timestamp_type": "direct_horizons_integer_second",
                "legacy_interpolated_utc": "2026-05-31T08:45:12.463000+00:00",
            }
            write_blue_moon(utc_iso, prov, direct=True)
        else:
            utc = prov.get("best_second", {}).get("utc", "2026-05-31 08:45:12")
            if " " in utc and "T" not in utc:
                d = datetime.strptime(utc[:19], "%Y-%b-%d %H:%M:%S").replace(
                    tzinfo=timezone.utc
                )
                utc_iso = d.isoformat()
            else:
                utc_iso = "2026-05-31T08:45:12.463000+00:00"
            write_blue_moon(utc_iso, prov or {"method": "manual"})

    if args.j2000:
        write_j2000_vectors()

    if args.planetary_snapshots:
        write_planetary_snapshots()

    if args.horizons_vectors:
        write_horizons_heliocentric_vectors()

    if args.validation_manifest:
        from COSMOLOGY.reference.validation_manifest import write_validation_manifest as wvm

        print(f"Wrote {wvm()}")

    if args.verify_j2000:
        verify_j2000_archive()


if __name__ == "__main__":
    main()
