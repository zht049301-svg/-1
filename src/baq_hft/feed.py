"""Buffered diff-depth feed that keeps an OrderBook in sync with a snapshot."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from baq_hft.events import DiffDepth
from baq_hft.obr import BookInvariantError, BookState, OrderBook, SequenceGap
from baq_hft.validity import DataValidity, ValidityMonitor, ValiditySample, validity_for

SnapshotProvider = Callable[[], tuple[int, list[tuple[float, float]], list[tuple[float, float]]]]


@dataclass
class FeedStats:
    messages: int = 0
    applied: int = 0
    dropped_old: int = 0
    gaps: int = 0
    resyncs: int = 0


class BookFeed:
    def __init__(
        self,
        symbol: str,
        snapshot_provider: SnapshotProvider,
        *,
        max_buffer: int = 1000,
        allow_resync: bool = True,
    ) -> None:
        self.symbol = symbol
        self.snapshot_provider = snapshot_provider
        self.max_buffer = max_buffer
        self.allow_resync = allow_resync
        self.book = OrderBook(symbol)
        self.book.start_buffering()
        self.buffer: list[DiffDepth] = []
        self.stats = FeedStats()
        self.monitor = ValidityMonitor()

    @property
    def validity(self) -> DataValidity:
        return validity_for(self.book.state)

    def start(self, snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]] | None = None) -> None:
        if snapshot is None:
            snapshot = self.snapshot_provider()
        self.book.apply_snapshot(*snapshot)
        self._replay_buffer()

    def on_diff(self, diff: DiffDepth) -> bool:
        self.stats.messages += 1
        self.monitor.mark_event(
            diff.recv_wall_ns if diff.recv_wall_ns is not None else diff.E * 1_000_000
        )
        if self.book.state in (BookState.SNAPSHOT_SYNC, BookState.LIVE_VALID):
            try:
                applied = self.book.apply_diff(
                    diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks)
                )
            except SequenceGap:
                self.stats.gaps += 1
                self.monitor.mark_sequence_error()
                self._buffer_and_resync(diff)
                return False
            except BookInvariantError:
                self.stats.gaps += 1
                self.monitor.mark_sequence_error()
                self.book.invalidate()
                return False
            if applied:
                self.stats.applied += 1
            else:
                self.stats.dropped_old += 1
            return applied
        self.buffer.append(diff)
        if len(self.buffer) >= self.max_buffer:
            self.resync()
        return False

    def resync(self) -> None:
        if not self.allow_resync:
            self.book.invalidate()
            self.buffer = []
            return
        self.stats.resyncs += 1
        self.book.resync()
        snapshot = self.snapshot_provider()
        self.book.apply_snapshot(*snapshot)
        self._replay_buffer()

    def validity_sample(self, now_ns: int | None = None) -> ValiditySample:
        return self.monitor.sample(self.book.state, now_ns)

    def _buffer_and_resync(self, diff: DiffDepth) -> None:
        self.buffer = [diff]
        self.resync()

    def _replay_buffer(self) -> None:
        buffered = self.buffer
        self.buffer = []
        for diff in buffered:
            try:
                self.book.apply_diff(
                    diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks)
                )
            except SequenceGap:
                self.stats.gaps += 1
                self.book.invalidate()
                break
            except BookInvariantError:
                self.stats.gaps += 1
                self.book.invalidate()
                break
