"""Feature primitives: TBI, OBI, microprice, OFI."""

from __future__ import annotations

EPS = 1e-12


def tbi(buy_qty: float, sell_qty: float) -> float:
    return (buy_qty - sell_qty) / (buy_qty + sell_qty + EPS)


def obi(bid_depth: float, ask_depth: float) -> float:
    return (bid_depth - ask_depth) / (bid_depth + ask_depth + EPS)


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
