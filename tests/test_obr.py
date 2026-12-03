from baq_hft.obr import BookState, OrderBook, SequenceGap


def _book() -> OrderBook:
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(100, [(99.0, 1.0)], [(101.0, 1.0)])
    return book


def test_snapshot_and_first_diff() -> None:
    book = _book()
    assert book.apply_diff(95, 105, 90, [(99.0, 2.0)], [(101.0, 3.0)])
    view = book.view()
    assert view.state is BookState.LIVE_VALID
    assert view.last_update_id == 105
    assert view.best_bid_qty == 2.0


def test_old_diff_is_ignored() -> None:
    book = _book()
    assert book.apply_diff(50, 90, 49, [(99.0, 9.0)], []) is False


def test_gap_invalidates() -> None:
    book = _book()
    book.apply_diff(95, 105, 90, [], [])
    try:
        book.apply_diff(106, 110, 104, [], [])
    except SequenceGap:
        pass
    else:
        raise AssertionError("gap must raise")
    assert book.state is BookState.INVALID


def test_zero_qty_removes_level() -> None:
    book = _book()
    book.apply_diff(95, 105, 90, [(99.0, 0.0)], [])
    assert 99.0 not in book.bids
