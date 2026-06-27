"""Architecture and reference-epoch tests."""

from __future__ import annotations

from COSMOLOGY.reference.epochs import J2000, all_reference_epochs_dict
from COSMOLOGY.time.j2000 import tt_seconds_since_j2000
from COSMOLOGY.time.leap_seconds import leap_second_table
from COSMOLOGY.utils.constants import J2000_JD


def test_j2000_mathematical_origin():
    scales = J2000.time_scales_at_epoch()
    assert scales["jd_tt"] == J2000_JD
    assert scales["tt_seconds_since_j2000"] == 0.0


def test_leap_second_table_not_empty():
    assert len(leap_second_table()) >= 20


def test_all_reference_epochs_have_roles():
    epochs = all_reference_epochs_dict()
    roles = {e["role"] for e in epochs}
    assert "mathematical_origin" in roles
    assert "calendrical_anchor" in roles
    assert "validation_event" in roles


def test_tt_since_j2000_at_oracle_epoch():
    from COSMOLOGY.time.atomic_time import mayan_seconds_since_epoch
    from COSMOLOGY.utils.constants import MAYAN_EPOCH

    t = mayan_seconds_since_epoch(MAYAN_EPOCH)
    assert t == 0.0
    tt_j2000 = tt_seconds_since_j2000(t)
    # Mayan Epoch (2012) is ~13 years after J2000.0 TT
    assert tt_j2000 > 0
    assert 400_000_000 < tt_j2000 < 420_000_000
