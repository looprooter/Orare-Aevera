"""Download ELP2000-82B coefficient files from IMCCE (published VI/79 series)."""

from __future__ import annotations

import re
import ssl
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "DATA" / "reference" / "elp82b"
BASE = "https://ftp.imcce.fr/pub/ephem/moon/elp82b/"


def _ssl_ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def list_files() -> list[str]:
    with urllib.request.urlopen(BASE, timeout=60, context=_ssl_ctx()) as r:
        html = r.read().decode("utf-8", errors="replace")
    names = re.findall(r'href="([^"?/][^"]*)"', html)
    return sorted({n for n in names if n.startswith("ELP")})


def fetch_all() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = list_files()
    print(f"Found {len(files)} ELP files")
    ctx = _ssl_ctx()
    for name in files:
        dest = OUT / name
        if dest.is_file() and dest.stat().st_size > 0:
            print(f"skip {name}")
            continue
        url = BASE + name
        with urllib.request.urlopen(url, timeout=120, context=ctx) as r:
            data = r.read()
        dest.write_bytes(data)
        print(f"saved {name} ({len(data)} bytes)")


if __name__ == "__main__":
    fetch_all()
