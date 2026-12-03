"""Data validity states derived from order book state."""

from __future__ import annotations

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
