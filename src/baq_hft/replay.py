"""Deterministic order book replay from snapshot + diff events.

Two orders are supported:

* ``event``: exchange event time (the default for causal book rebuilding);
* ``arrival``: local receive wall time (a diagnostic view, not exchange order).
"""

from __future__ import annotations

import hashlib
import json
from typing import Iterable, Literal

from baq_hft.events import DiffDepth
from baq_hft.obr import OrderBook


def replay(
    snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]],
    diffs: Iterable[DiffDepth],
    *,
    order: Literal["event", "arrival"] = "event",
    symbol: str = "BTCUSDT",
) -> OrderBook:
    values = list(diffs)
    if order == "event":
        values.sort(key=lambda diff: (diff.E, diff.U, diff.u))
    elif order == "arrival":
        values.sort(
            key=lambda diff: (
                diff.recv_wall_ns if diff.recv_wall_ns is not None else diff.E * 1_000_000,
                diff.recv_mono_ns if diff.recv_mono_ns is not None else 0,
                diff.U,
            )
        )
    else:
        raise ValueError("order must be 'event' or 'arrival'")
    book = OrderBook(symbol)
    book.start_buffering()
    book.apply_snapshot(*snapshot)
    for diff in values:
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
