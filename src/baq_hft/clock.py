"""Dual-time model: exchange time vs local receive/process time."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EventClock:
    exchange_event_ms: int
    recv_wall_ns: int
    recv_mono_ns: int
    exchange_tx_ms: int | None = None
    process_mono_ns: int | None = None

    def __post_init__(self) -> None:
        if self.exchange_event_ms < 0:
            raise ValueError("exchange_event_ms must be non-negative")
        if self.recv_wall_ns <= 0 or self.recv_mono_ns <= 0:
            raise ValueError("receive clocks must be positive")
        if self.process_mono_ns is not None and self.process_mono_ns < self.recv_mono_ns:
            raise ValueError("process time cannot precede receive time")
