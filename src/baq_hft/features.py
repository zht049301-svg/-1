"""Feature primitives: TBI, OBI, microprice, OFI."""

from __future__ import annotations

from collections.abc import Iterable

EPS = 1e-12


def tbi(buy_qty: float, sell_qty: float) -> float:
    return (buy_qty - sell_qty) / (buy_qty + sell_qty + EPS)


def tbi_from_trades(trades: Iterable[tuple[float, float, bool]]) -> tuple[float, float]:
    """Return (TBI_q, TBI_nq) from (q, nq, buyer_is_maker) trades."""
    buy_q = sell_q = buy_nq = sell_nq = 0.0
    for qty, normal_qty, maker in trades:
        if maker:
            sell_q += qty
            sell_nq += normal_qty
        else:
            buy_q += qty
            buy_nq += normal_qty
    return tbi(buy_q, sell_q), tbi(buy_nq, sell_nq)


def obi(bid_depth: float, ask_depth: float) -> float:
    return (bid_depth - ask_depth) / (bid_depth + ask_depth + EPS)


def multi_level_obi(bid_depths: list[float], ask_depths: list[float]) -> float:
    if len(bid_depths) != len(ask_depths):
        raise ValueError("bid/ask depth levels must match")
    return obi(sum(bid_depths), sum(ask_depths))


def microprice(best_bid: float, bid_qty: float, best_ask: float, ask_qty: float) -> float:
    depth = bid_qty + ask_qty
    if depth <= 0:
        return 0.0
    return (best_ask * bid_qty + best_bid * ask_qty) / depth


def ofi(
    prev_bid: float,
    prev_bid_qty: float,
    bid: float,
    bid_qty: float,
    prev_ask: float,
    prev_ask_qty: float,
    ask: float,
    ask_qty: float,
) -> float:
    bid_part = (bid_qty if bid >= prev_bid else 0.0) - (
        prev_bid_qty if bid <= prev_bid else 0.0
    )
    ask_part = (ask_qty if ask <= prev_ask else 0.0) - (
        prev_ask_qty if ask >= prev_ask else 0.0
    )
    return bid_part - ask_part
