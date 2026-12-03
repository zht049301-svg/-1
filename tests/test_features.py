from baq_hft.features import (
    FeatureEngine,
    continuation_score,
    feature_digest,
    microprice,
    momentum,
    multi_level_ofi,
    no_trade_classifier,
    obi,
    ofi,
    ofi_tbi_combo,
    reversal,
    tbi,
)
from baq_hft.obr import OrderBook
from baq_hft.validity import DataValidity


def test_tbi() -> None:
    assert tbi(2, 1) > 0
    assert tbi(1, 2) < 0
    assert tbi(0, 0) == 0


def test_obi_and_microprice() -> None:
    assert obi(10, 5) > 0
    assert microprice(100, 10, 102, 10) == 101


def test_ofi_signs() -> None:
    assert ofi(100, 1, 100, 2, 101, 1, 101, 1) > 0
    assert ofi(100, 1, 100, 1, 101, 1, 101, 2) < 0


def test_multi_level_and_h03_h07() -> None:
    assert multi_level_ofi(
        [(100, 1), (99, 2)],
        [(101, 1), (102, 2)],
        [(100, 3), (99, 2)],
        [(101, 1), (102, 2)],
    ) > 0
    assert momentum(101, 100) > 0
    assert reversal(momentum(101, 100)) < 0
    assert ofi_tbi_combo(1.0, 1.0) == 1.0
    assert continuation_score(1.0, 1.0) == 1.0


def test_h09_gate_can_only_no_trade() -> None:
    decision = no_trade_classifier(
        "LONG_RESEARCH",
        validity=DataValidity.STALE,
        spread_bps=10,
        depth_notional=10,
        age_ms=10_000,
    )
    assert decision.action == "NO_TRADE"
    assert "validity_stale" in decision.reasons


def test_feature_engine_is_reproducible() -> None:
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(100, [(99.0, 1.0)], [(101.0, 1.0)])
    book.apply_diff(95, 105, 90, [(99.0, 2.0)], [])
    one = FeatureEngine()
    vector_one = one.update(book, 1_000_000_000, trades=[(1.0, 1.0, False)])
    two = FeatureEngine()
    vector_two = two.update(book, 1_000_000_000, trades=[(1.0, 1.0, False)])
    assert vector_one.digest() == vector_two.digest()
    assert feature_digest(one.vectors) == feature_digest(two.vectors)
    assert set(vector_one.windows) == {1, 5, 10, 30, 60}


def test_future_truncation_does_not_change_prefix_features() -> None:
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(100, [(99.0, 1.0)], [(101.0, 1.0)])
    book.apply_diff(95, 105, 90, [(99.0, 2.0)], [])
    short = FeatureEngine()
    first = short.update(book, 1_000_000_000, trades=[(1.0, 1.0, False)])
    short_vector = first.digest()
    long = FeatureEngine()
    long.update(book, 1_000_000_000, trades=[(1.0, 1.0, False)])
    long.update(book, 2_000_000_000, trades=[(2.0, 2.0, False)])
    assert long.vectors[0].digest() == short_vector
