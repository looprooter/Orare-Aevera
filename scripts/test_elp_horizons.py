import json
from datetime import datetime
from pathlib import Path

from COSMOLOGY.astronomy.lunar import lunar_position_enhanced
from COSMOLOGY.ephemeris.elp2000_full import elp2000_geocentric_moon
from COSMOLOGY.ephemeris.vsop87 import VSOP87Backend
from COSMOLOGY.observatory.crosscheck import compare_body
from COSMOLOGY.observatory.external_reference import _body_from_json
from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "DATA/horizons/drift_validation/horizons_j2000.json").read_text())
moon_ref = _body_from_json(data["bodies"]["moon"])
t = mayan_seconds_since_epoch(datetime.fromisoformat(data["utc_iso"]))
meeus = lunar_position_enhanced(t, VSOP87Backend())
elp_lon, elp_lat, elp_dist = elp2000_geocentric_moon(t)
print("horizons", moon_ref.ecliptic_longitude_deg, moon_ref.ecliptic_latitude_deg)
print("meeus", meeus.ecliptic_longitude_deg, meeus.ecliptic_latitude_deg)
print("elp", elp_lon, elp_lat)
print("meeus vs hz", compare_body("moon", {
    "ecliptic_longitude_deg": meeus.ecliptic_longitude_deg,
    "ecliptic_latitude_deg": meeus.ecliptic_latitude_deg,
    "distance_au": meeus.distance_au,
    "frame": meeus.frame.value,
}, moon_ref, "meeus", t))
print("elp vs hz", compare_body("moon", {
    "ecliptic_longitude_deg": elp_lon,
    "ecliptic_latitude_deg": elp_lat,
    "distance_au": elp_dist,
    "frame": "MEAN_ECLIPTIC_OF_DATE",
}, moon_ref, "elp", t))
