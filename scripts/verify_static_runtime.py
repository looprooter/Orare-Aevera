"""One-shot runtime smoke test for Phase 20.5 (used by packaging verification)."""
from __future__ import annotations

import json
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8001"

checks = [
    f"{BASE}/health",
    f"{BASE}/observatory",
    f"{BASE}/calendar",
    f"{BASE}/calendar/now",
    f"{BASE}/cosmology/live",
]

for url in checks:
    with urllib.request.urlopen(url, timeout=30) as resp:
        body = resp.read()
        print(f"OK {url} status={resp.status} bytes={len(body)}")

with urllib.request.urlopen(f"{BASE}/health", timeout=30) as resp:
    health = json.loads(resp.read())
    assert health.get("status") == "ok", health
    print("health:", json.dumps(health))

print("RUNTIME_SMOKE_OK")
