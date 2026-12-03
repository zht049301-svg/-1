"""Official RPI endpoint and parser tests (no network)."""

from __future__ import annotations

from baq_hft.events import parse_diff_depth
from baq_hft.snapshot import depth_request_weight, parse_rpi_depth_snapshot


def test_rpi_snapshot_shape() -> None:
    last, bids, asks = parse_rpi_depth_snapshot(
        {
            "lastUpdateId": 1027024,
            "bids": [["4.00000000", "431.00000000"]],
            "asks": [["4.00000200", "12.00000000"]],
        }
    )
    assert last == 1027024
    assert bids == [(4.0, 431.0)]
    assert asks == [(4.000002, 12.0)]


def test_rpi_stream_marked_separately() -> None:
    event = parse_diff_depth(
        {
            "s": "BTCUSDT",
            "E": 1,
            "T": 2,
            "U": 3,
            "u": 4,
            "pu": 2,
            "b": [["100", "1"]],
            "a": [["101", "1"]],
            "ps": "BTCUSDT",
            "st": 1,
        },
        is_rpi=True,
    )
    assert event.is_rpi
    assert event.symbol == "BTCUSDT"


def test_depth_weights() -> None:
    assert depth_request_weight(100) == 5
    assert depth_request_weight(1000) == 20
