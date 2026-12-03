"""RPI OOS comparison tests."""

from __future__ import annotations

from baq_hft.rpi_oos import compare_rpi_reports


def test_confirmation_requires_same_sign_and_threshold() -> None:
    first = {"horizons": {"5s": {"ics": {"mid_diff_bps": -0.1}, "family_wise_threshold": 0.05}}}
    second = {"horizons": {"5s": {"ics": {"mid_diff_bps": -0.08}, "family_wise_threshold": 0.05}}}
    assert compare_rpi_reports(first, second)["confirmed"]
    second["horizons"]["5s"]["ics"]["mid_diff_bps"] = 0.08
    assert not compare_rpi_reports(first, second)["confirmed"]
