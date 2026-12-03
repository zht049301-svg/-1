"""No-trade Paper control tests."""

from __future__ import annotations

from baq_hft.obr import BookState, OrderBook
from baq_hft.paper import NoTradePaper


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
