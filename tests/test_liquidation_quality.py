"""Liquidation quality gate tests."""

from __future__ import annotations

from baq_hft.liquidation_quality import evaluate_liquidation_capture


def test_quality_requires_matching_raw_and_parquet(tmp_path) -> None:
    # The full capture fixture is covered by the capture integration; this
    # test asserts the missing-artifact failure is fail-closed.
    try:
        evaluate_liquidation_capture(tmp_path)
    except FileNotFoundError:
        pass
    else:
        raise AssertionError("missing liquidation artifacts must fail")
