"""Order book reconstruction with snapshot + U/u/pu sequencing."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class BookState(str, Enum):
    UNINITIALIZED = "UNINITIALIZED"
    BUFFERING = "BUFFERING"
    SNAPSHOT_SYNC = "SNAPSHOT_SYNC"
    LIVE_VALID = "LIVE_VALID"
    INVALID = "INVALID"
    RESYNC = "RESYNC"


class SequenceGap(RuntimeError):
    pass


class BookInvariantError(RuntimeError):
    pass


@dataclass(frozen=True)
class BookView:
    symbol: str
    state: BookState
    last_update_id: int
    best_bid: float | None
    best_bid_qty: float | None
    best_ask: float | None
    best_ask_qty: float | None


class OrderBook:
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self.state = BookState.UNINITIALIZED
        self.last_update_id = 0
        self.bids: dict[float, float] = {}
        self.asks: dict[float, float] = {}

    def start_buffering(self) -> None:
        if self.state is BookState.UNINITIALIZED:
            self.state = BookState.BUFFERING

    def apply_snapshot(
        self,
        last_update_id: int,
        bids: list[tuple[float, float]],
        asks: list[tuple[float, float]],
    ) -> None:
        if self.state not in (BookState.UNINITIALIZED, BookState.BUFFERING, BookState.RESYNC):
            raise ValueError(f"snapshot not allowed in {self.state}")
        self.bids = {price: qty for price, qty in bids if qty > 0}
        self.asks = {price: qty for price, qty in asks if qty > 0}
        self.last_update_id = int(last_update_id)
        self.state = BookState.SNAPSHOT_SYNC

    def apply_diff(
        self,
        U: int,
        u: int,
        pu: int,
        bids: list[tuple[float, float]],
        asks: list[tuple[float, float]],
    ) -> bool:
        if self.state not in (BookState.SNAPSHOT_SYNC, BookState.LIVE_VALID):
            raise ValueError(f"diff not allowed in {self.state}")
        if u < self.last_update_id:
            return False
        if self.state is BookState.SNAPSHOT_SYNC:
            if not (U <= self.last_update_id <= u):
                self.invalidate()
                raise SequenceGap("first diff does not cover snapshot")
        else:
            if pu != self.last_update_id:
                self.invalidate()
                raise SequenceGap(f"pu {pu} != last_update_id {self.last_update_id}")
        self._apply(bids, asks)
        self.last_update_id = int(u)
        self.state = BookState.LIVE_VALID
        return True

    def _apply(self, bids: list[tuple[float, float]], asks: list[tuple[float, float]]) -> None:
        for price, qty in bids:
            if qty <= 0:
                self.bids.pop(price, None)
            else:
                self.bids[price] = qty
        for price, qty in asks:
            if qty <= 0:
                self.asks.pop(price, None)
            else:
                self.asks[price] = qty
        if self.bids and self.asks and max(self.bids) >= min(self.asks):
            self.invalidate()
            raise BookInvariantError("crossed or locked book")

    def invalidate(self) -> None:
        self.state = BookState.INVALID
        self.bids.clear()
        self.asks.clear()

    def resync(self) -> None:
        self.state = BookState.RESYNC
        self.bids.clear()
        self.asks.clear()

    def depth(self, levels: int = 5) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
        if levels <= 0:
            raise ValueError("levels must be positive")
        bids = sorted(self.bids.items(), reverse=True)[:levels]
        asks = sorted(self.asks.items())[:levels]
        return bids, asks

    def view(self) -> BookView:
        best_bid = max(self.bids) if self.bids else None
        best_ask = min(self.asks) if self.asks else None
        return BookView(
            symbol=self.symbol,
            state=self.state,
            last_update_id=self.last_update_id,
            best_bid=best_bid,
            best_bid_qty=self.bids.get(best_bid) if best_bid is not None else None,
            best_ask=best_ask,
            best_ask_qty=self.asks.get(best_ask) if best_ask is not None else None,
        )
