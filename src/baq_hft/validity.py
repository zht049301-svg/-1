"""Data validity states derived from order book state and freshness."""

from __future__ import annotations

import time
from dataclasses import dataclass
from enum import Enum

from baq_hft.obr import BookState


class DataValidity(str, Enum):
    VALID = "VALID"
    DEGRADED = "DEGRADED"
    STALE = "STALE"
    INVALID = "INVALID"
    RECOVERING = "RECOVERING"


def validity_for(state: BookState) -> DataValidity:
    if state is BookState.LIVE_VALID:
        return DataValidity.VALID
    if state is BookState.INVALID:
        return DataValidity.INVALID
    return DataValidity.RECOVERING


@dataclass(frozen=True)
class ValiditySample:
    validity: DataValidity
    age_ms: float | None
    reason: str


class ValidityMonitor:
    """Map book state, sequence health, and age to the five-state contract.

    Thresholds are explicitly local policy values and are not claimed to be
    exchange-measured limits.  The defaults are deliberately conservative for
    a research capture; a caller can lower them for a low-latency experiment.
    """

    def __init__(
        self,
        *,
        degraded_after_ms: float = 1_000.0,
        stale_after_ms: float = 5_000.0,
    ) -> None:
        if degraded_after_ms <= 0 or stale_after_ms <= degraded_after_ms:
            raise ValueError("require 0 < degraded_after_ms < stale_after_ms")
        self.degraded_after_ms = degraded_after_ms
        self.stale_after_ms = stale_after_ms
        self.last_event_ns: int | None = None
        self.sequence_errors = 0
        self.last_reason = "uninitialized"

    def mark_event(self, event_ns: int) -> None:
        if self.last_event_ns is None or event_ns > self.last_event_ns:
            self.last_event_ns = int(event_ns)

    def mark_sequence_error(self) -> None:
        self.sequence_errors += 1

    def reset(self) -> None:
        self.sequence_errors = 0
        self.last_reason = "reset"

    def sample(self, state: BookState, now_ns: int | None = None) -> ValiditySample:
        now = time.time_ns() if now_ns is None else int(now_ns)
        age_ms = None
        if self.last_event_ns is not None:
            age_ms = max(0.0, (now - self.last_event_ns) / 1_000_000)
        if state is BookState.INVALID:
            self.last_reason = "book_invalid"
            return ValiditySample(DataValidity.INVALID, age_ms, self.last_reason)
        if state in {
            BookState.UNINITIALIZED,
            BookState.BUFFERING,
            BookState.SNAPSHOT_SYNC,
            BookState.RESYNC,
        }:
            self.last_reason = f"book_{state.value.lower()}"
            return ValiditySample(DataValidity.RECOVERING, age_ms, self.last_reason)
        if age_ms is not None and age_ms >= self.stale_after_ms:
            self.last_reason = "stale_event"
            return ValiditySample(DataValidity.STALE, age_ms, self.last_reason)
        if self.sequence_errors:
            self.last_reason = "sequence_error"
            return ValiditySample(DataValidity.DEGRADED, age_ms, self.last_reason)
        if age_ms is not None and age_ms >= self.degraded_after_ms:
            self.last_reason = "delayed_event"
            return ValiditySample(DataValidity.DEGRADED, age_ms, self.last_reason)
        self.last_reason = "live_valid"
        return ValiditySample(DataValidity.VALID, age_ms, self.last_reason)
