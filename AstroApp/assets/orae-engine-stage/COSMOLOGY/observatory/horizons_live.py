"""Live JPL Horizons fetch (Observatory only — requires network)."""

from __future__ import annotations

import re
import ssl
import urllib.parse
import urllib.request
from datetime import datetime, timezone

from COSMOLOGY.observatory.external_reference import ExternalBodyReference


def _ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def fetch_horizons_geocentric_ecliptic(
    body_id: str,
    utc_dt: datetime,
) -> ExternalBodyReference:
    """Fetch single geocentric apparent ecliptic position from Horizons."""
    if utc_dt.tzinfo is None:
        utc_dt = utc_dt.replace(tzinfo=timezone.utc)
    stamp = utc_dt.strftime("%Y-%m-%d %H:%M:%S")
    params = {
        "format": "text",
        "COMMAND": body_id,
        "EPHEM_TYPE": "OBSERVER",
        "CENTER": "500@399",
        "START_TIME": f"'{stamp}'",
        "STOP_TIME": f"'{stamp}'",
        "STEP_SIZE": "'1 m'",
        "QUANTITIES": "'31,20'",
        "REF_PLANE": "ECLIPTIC",
        "APPARENT": "AIRLESS",
        "CAL_FORMAT": "CAL",
        "TIME_DIGITS": "SECONDS",
        "ANG_FORMAT": "DEG",
    }
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(params)
    with urllib.request.urlopen(url, timeout=90, context=_ssl_context()) as resp:
        text = resp.read().decode()

    for line in text.split("\n"):
        m = re.match(r"\s*\d{4}-\w+-\d+\s+\d+:\d+:\d+\s+([\d\.-]+)\s+([\d\.-]+)\s+([\d\.-]+)", line)
        if m:
            return ExternalBodyReference(
                ecliptic_longitude_deg=float(m.group(1)),
                ecliptic_latitude_deg=float(m.group(2)),
                distance_au=float(m.group(3)),
                frame="ECLIPTIC_OF_DATE",
            )
    raise RuntimeError(f"Horizons parse failed for body {body_id}")
