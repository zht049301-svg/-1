"""Liquidation parser, aggregation and storage tests."""

from __future__ import annotations

from baq_hft.edl import ParquetEventStore
from baq_hft.events import parse_liquidation
from baq_hft.liquidation import aggregate_liquidations, summarize_liquidations


def payload(side: str = "SELL", qty: str = "2", price: str = "100") -> dict:
    return {
        "stream": "!forceOrder@arr",
        "data": {
            "e": "forceOrder",
            "E": 1_000,
            "o": {
                "s": "BTCUSDT",
                "S": side,
                "o": "LIMIT",
                "f": "IOC",
                "q": qty,
                "p": price,
                "ap": price,
                "X": "FILLED",
                "l": qty,
                "z": qty,
                "T": 999,
            },
            "ps": "BTCUSDT",
            "st": 1,
        },
    }


def test_parse_nested_liquidation() -> None:
    order = parse_liquidation(payload())
    assert order.symbol == "BTCUSDT"
    assert order.side == "SELL"
    assert order.qty == 2.0
    assert order.trade_time == 999


def test_aggregate_and_store(tmp_path) -> None:
    orders = [
        parse_liquidation(payload("SELL", "2", "100")),
        parse_liquidation(payload("BUY", "1", "100")),
    ]
    windows = aggregate_liquidations(orders)
    assert len(windows) == 1
    assert windows[0].count == 2
    assert windows[0].sell_notional == 200.0
    assert windows[0].buy_notional == 100.0
    summary = summarize_liquidations(orders)
    assert summary["events"] == 2
    store = ParquetEventStore(tmp_path)
    store.write_liquidations(orders)
    assert len(store.read_liquidations("BTCUSDT")) == 2


def test_um_only_filters_coin_margined(tmp_path) -> None:
    um = parse_liquidation(payload())
    cm_payload = payload()
    cm_payload["data"]["st"] = 2
    cm = parse_liquidation(cm_payload)
    store = ParquetEventStore(tmp_path)
    store.write_liquidations([um, cm])
    assert len(store.read_liquidations()) == 2
    assert len(store.read_liquidations(um_only=True)) == 1


def test_liquidation_st_can_live_inside_order() -> None:
    nested = payload()
    nested["data"].pop("st", None)
    nested["data"]["o"]["st"] = 2
    order = parse_liquidation(nested)
    assert order.st == 2
