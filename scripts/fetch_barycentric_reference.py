#!/usr/bin/env python3
"""Build or fetch DATA/horizons/barycentric reference vectors (Phase 10)."""

from __future__ import annotations

import argparse
import json
import re
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

from DATA.paths import paths

BODY_IDS = {
    "sun": "10",
    "earth": "399",
    "jupiter": "599",
    "saturn": "699",
}


def _ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def parse_horizons_vectors(text: str, target_jd: float) -> dict:
    in_data = False
    best = None
    pending_jd = pending_pos = pending_vel = None

    def flush() -> None:
        nonlocal best, pending_jd, pending_pos, pending_vel
        if pending_jd is None or pending_pos is None:
            pending_jd = pending_pos = pending_vel = None
            return
        entry = {"jd_tdb": pending_jd, "position": pending_pos, "velocity": pending_vel}
        dist = abs(entry["jd_tdb"] - target_jd)
        if best is None or dist < best[0]:
            best = (dist, entry)
        pending_jd = pending_pos = pending_vel = None

    for line in text.split("\n"):
        if "$$SOE" in line:
            in_data = True
            continue
        if "$$EOE" in line:
            flush()
            break
        if not in_data or not line.strip():
            continue
        jd_m = re.match(r"^\s*([\d\.]+)\s*=", line)
        if jd_m:
            flush()
            pending_jd = float(jd_m.group(1))
            continue
        nums = re.findall(r"[-+]?(?:\d+\.\d+|\d+)(?:[eE][-+]?\d+)?", line)
        if pending_jd is None or len(nums) < 3:
            continue
        if pending_pos is None:
            pending_pos = {"x": float(nums[0]), "y": float(nums[1]), "z": float(nums[2])}
            if len(nums) >= 6:
                pending_vel = {"vx": float(nums[3]), "vy": float(nums[4]), "vz": float(nums[5])}
                flush()
        else:
            pending_vel = {"vx": float(nums[0]), "vy": float(nums[1]), "vz": float(nums[2])}
            flush()

    if best is None:
        raise RuntimeError("No vector data in Horizons response")
    return best[1]


def fetch_barycentric_epoch(epoch_id: str, utc_iso: str) -> Path:
    dt = datetime.fromisoformat(utc_iso)
    t0 = (dt - timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
    t1 = (dt + timedelta(seconds=1)).strftime("%Y-%m-%d %H:%M:%S")
    bodies = {}
    for name, bid in BODY_IDS.items():
        params = {
            "format": "text",
            "COMMAND": bid,
            "EPHEM_TYPE": "VECTORS",
            "CENTER": "500@0",
            "START_TIME": f"'{t0}'",
            "STOP_TIME": f"'{t1}'",
            "STEP_SIZE": "'1 m'",
            "REF_PLANE": "ECLIPTIC",
            "REF_SYSTEM": "J2000",
            "OUT_UNITS": "AU-D",
            "VEC_TABLE": "2",
            "VEC_LABELS": "NO",
            "CAL_FORMAT": "CAL",
        }
        url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(params)
        with urllib.request.urlopen(url, timeout=120, context=_ctx()) as resp:
            text = resp.read().decode()
        parsed = parse_horizons_vectors(text, target_jd=2451545.0)
        bodies[name] = {
            "position": parsed["position"],
            "velocity": parsed["velocity"],
            "frame": "J2000 ecliptic barycentric",
            "origin": "SOLAR_SYSTEM_BARYCENTER",
            "jd_tdb": parsed["jd_tdb"],
        }
        print(f"  {name}: JD {parsed['jd_tdb']:.9f}")

    payload = {
        "epoch_id": epoch_id,
        "utc_iso": utc_iso,
        "source": "NASA/JPL Horizons DE441",
        "provenance": {
            "CENTER": "500@0 (Solar System Barycenter)",
            "REF_SYSTEM": "J2000",
            "REF_PLANE": "ECLIPTIC",
        },
        "bodies": bodies,
    }
    out_dir = paths.horizons / "barycentric"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{epoch_id}.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def build_j2000_from_reference() -> Path:
    ref = json.loads((paths.reference / "j2000_state_vectors.json").read_text(encoding="utf-8"))
    bodies_by_name = {b["name"].lower(): b for b in ref["bodies"]}
    sun = bodies_by_name["sun"]
    ssb_pos = sun["position"]
    ssb_vel = sun["velocity"]

    def to_bary(name: str) -> dict:
        helio = bodies_by_name[name]
        p, v = helio["position"], helio["velocity"]
        return {
            "position": {
                "x": p["x"] + ssb_pos["x"],
                "y": p["y"] + ssb_pos["y"],
                "z": p["z"] + ssb_pos["z"],
            },
            "velocity": {
                "vx": v["vx"] + ssb_vel["vx"],
                "vy": v["vy"] + ssb_vel["vy"],
                "vz": v["vz"] + ssb_vel["vz"],
            },
            "frame": "J2000 ecliptic barycentric",
            "origin": "SOLAR_SYSTEM_BARYCENTER",
            "jd_tdb": helio["jd_tdb"],
        }

    out_bodies = {
        "sun": {
            "position": ssb_pos,
            "velocity": ssb_vel,
            "frame": sun["frame"],
            "origin": "SOLAR_SYSTEM_BARYCENTER",
            "jd_tdb": sun["jd_tdb"],
        },
    }
    for name in ("earth", "jupiter", "saturn"):
        out_bodies[name] = to_bary(name)

    payload = {
        "epoch_id": "j2000",
        "utc_iso": "2000-01-01T12:00:00+00:00",
        "target_jd_tdb": ref["target_jd_tdb"],
        "source": ref["source"],
        "provenance": ref["provenance"],
        "bodies": out_bodies,
    }
    out_dir = paths.horizons / "barycentric"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / "j2000.json"
    out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--j2000", action="store_true", help="Build j2000 from reference archive")
    parser.add_argument("--blue-moon", action="store_true", help="Fetch blue_moon_2026 from Horizons")
    args = parser.parse_args()
    if args.j2000:
        print(f"Wrote {build_j2000_from_reference()}")
    if args.blue_moon:
        print("Fetching blue_moon_2026...")
        print(f"Wrote {fetch_barycentric_epoch('blue_moon_2026', '2026-05-31T08:45:12.463000+00:00')}")
    if not args.j2000 and not args.blue_moon:
        print(f"Wrote {build_j2000_from_reference()}")


if __name__ == "__main__":
    main()
