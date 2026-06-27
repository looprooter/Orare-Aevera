"""Legacy SWAS v2 boundary optimizer — superseded by swas_v2_reconciler."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.skip(
    reason="superseded by tests/test_calendar_swas_v2_reconciler.py (transfer reconciler)"
)
