"""Deterministic order book replay from snapshot + diff events."""

from __future__ import annotations

import hashlib
import json
from typing import Iterable

from baq_hft.events import DiffDepth
from baq_hft.obr import OrderBook


def replay(
    snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]],
    diffs: Iterable[DiffDepth],
) -> OrderBook:
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    for diff in diffs:
        book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
    return book


def book_digest(book: OrderBook, top_n: int = 20) -> str:
    view = book.view()
    payload = {
        "state": view.state.value,
        "last_update_id": view.last_update_id,
        "bids": sorted(book.bids.items(), reverse=True)[:top_n],
        "asks": sorted(book.asks.items())[:top_n],
    }
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()
