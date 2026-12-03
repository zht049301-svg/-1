"""No-trade Paper control tests."""

from __future__ import annotations

from baq_hft.features import FeatureEngine
from baq_hft.obr import BookState, OrderBook
from baq_hft.paper import ForwardFeaturePaper, NoTradePaper


def test_no_trade_paper_records_decisions() -> None:
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(100, [(99.0, 1.0)], [(101.0, 1.0)])
    book.apply_diff(95, 105, 90, [(99.0, 2.0)], [])
    paper = NoTradePaper("BTCUSDT")
    paper.on_book(book.view())
    summary = paper.summary()
    assert summary["trades"] == 0
    assert summary["events"] == 1
    assert summary["actions"] == {"NO_TRADE": 1}
    assert book.state is BookState.LIVE_VALID


def test_forward_feature_paper_never_fills() -> None:
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(100, [(99.0, 1.0)], [(101.0, 1.0)])
    book.apply_diff(95, 105, 90, [(99.0, 2.0)], [])
    vector = FeatureEngine().update(book, 1_000_000_000)
    paper = ForwardFeaturePaper("BTCUSDT")
    paper.on_feature(vector)
    summary = paper.summary()
    assert summary["events"] == 1
    assert summary["trades"] == 0
    assert "taker_cost_gate" in summary["reasons"] or "no_trade_filter" in summary["reasons"]
