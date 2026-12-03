"""Raw and normalized event models for Binance USD-M public streams.

The normalized models deliberately keep receive-time metadata.  Event time is
the exchange timestamp; receive time is a local observation and must never be
silently replaced by event time during replay.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

SCHEMA_VERSION = "hft-event-v2"


@dataclass(frozen=True)
class RawEvent:
    connection_id: str
    stream_type: str
    recv_wall_ns: int
    recv_mono_ns: int
    payload: dict = field(default_factory=dict)
    schema_version: str = SCHEMA_VERSION

    def to_json(self) -> str:
        return json.dumps(
            {
                "connection_id": self.connection_id,
                "stream_type": self.stream_type,
                "recv_wall_ns": self.recv_wall_ns,
                "recv_mono_ns": self.recv_mono_ns,
                "payload": self.payload,
                "schema_version": self.schema_version,
            },
            ensure_ascii=False,
            sort_keys=True,
        )


@dataclass(frozen=True)
class DiffDepth:
    symbol: str
    E: int
    U: int
    u: int
    pu: int
    bids: tuple[tuple[float, float], ...]
    asks: tuple[tuple[float, float], ...]
    T: int | None = None
    ps: str | None = None
    st: int | None = None
    recv_wall_ns: int | None = None
    recv_mono_ns: int | None = None
    connection_id: str | None = None
    stream_type: str | None = None
    is_rpi: bool = False
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class AggTrade:
    symbol: str
    E: int
    T: int
    a: int
    p: float
    q: float
    nq: float | None
    f: int
    l: int  # noqa: E741 - official Binance field name
    m: bool
    recv_wall_ns: int | None = None
    recv_mono_ns: int | None = None
    connection_id: str | None = None
    stream_type: str | None = None
    schema_version: str = SCHEMA_VERSION


@dataclass(frozen=True)
class LiquidationOrder:
    symbol: str
    side: str
    order_type: str
    time_in_force: str
    qty: float
    price: float
    average_price: float
    status: str
    last_filled_qty: float
    accumulated_qty: float
    trade_time: int
    E: int
    ps: str | None = None
    st: int | None = None
    recv_wall_ns: int | None = None
    recv_mono_ns: int | None = None
    connection_id: str | None = None
    stream_type: str | None = None
    schema_version: str = SCHEMA_VERSION


def parse_diff_depth(
    payload: dict,
    *,
    is_rpi: bool = False,
    recv_wall_ns: int | None = None,
    recv_mono_ns: int | None = None,
    connection_id: str | None = None,
    stream_type: str | None = None,
) -> DiffDepth:
    required = ("s", "E", "U", "u", "pu", "b", "a")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"missing diff depth fields: {missing}")
    return DiffDepth(
        symbol=str(payload["s"]),
        E=int(payload["E"]),
        U=int(payload["U"]),
        u=int(payload["u"]),
        pu=int(payload["pu"]),
        bids=tuple((float(level[0]), float(level[1])) for level in payload["b"]),
        asks=tuple((float(level[0]), float(level[1])) for level in payload["a"]),
        T=int(payload["T"]) if payload.get("T") is not None else None,
        ps=str(payload["ps"]) if payload.get("ps") is not None else None,
        st=int(payload["st"]) if payload.get("st") is not None else None,
        recv_wall_ns=recv_wall_ns,
        recv_mono_ns=recv_mono_ns,
        connection_id=connection_id,
        stream_type=stream_type,
        is_rpi=is_rpi,
    )


def parse_agg_trade(
    payload: dict,
    *,
    recv_wall_ns: int | None = None,
    recv_mono_ns: int | None = None,
    connection_id: str | None = None,
    stream_type: str | None = None,
) -> AggTrade:
    required = ("s", "E", "T", "a", "p", "q", "f", "l", "m")
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"missing agg trade fields: {missing}")
    last_id = int(payload["l"])
    return AggTrade(
        symbol=str(payload["s"]),
        E=int(payload["E"]),
        T=int(payload["T"]),
        a=int(payload["a"]),
        p=float(payload["p"]),
        q=float(payload["q"]),
        nq=float(payload["nq"]) if payload.get("nq") is not None else None,
        f=int(payload["f"]),
        l=last_id,
        m=bool(payload["m"]),
        recv_wall_ns=recv_wall_ns,
        recv_mono_ns=recv_mono_ns,
        connection_id=connection_id,
        stream_type=stream_type,
    )


def parse_liquidation(
    payload: dict,
    *,
    recv_wall_ns: int | None = None,
    recv_mono_ns: int | None = None,
    connection_id: str | None = None,
    stream_type: str | None = None,
) -> LiquidationOrder:
    """Parse the nested ``o`` object of Binance's forceOrder stream."""
    body = payload.get("data", payload)
    order = body.get("o")
    if not isinstance(order, dict):
        raise ValueError("missing forceOrder.o object")
    required = ("s", "S", "o", "f", "q", "p", "ap", "X", "l", "z", "T")
    missing = [key for key in required if key not in order]
    if missing:
        raise ValueError(f"missing liquidation fields: {missing}")
    return LiquidationOrder(
        symbol=str(order["s"]),
        side=str(order["S"]),
        order_type=str(order["o"]),
        time_in_force=str(order["f"]),
        qty=float(order["q"]),
        price=float(order["p"]),
        average_price=float(order["ap"]),
        status=str(order["X"]),
        last_filled_qty=float(order["l"]),
        accumulated_qty=float(order["z"]),
        trade_time=int(order["T"]),
        E=int(body["E"]) if body.get("E") is not None else int(order["T"]),
        ps=str(body["ps"]) if body.get("ps") is not None else order.get("ps"),
        st=(
            int(body["st"])
            if body.get("st") is not None
            else int(order["st"])
            if order.get("st") is not None
            else None
        ),
        recv_wall_ns=recv_wall_ns,
        recv_mono_ns=recv_mono_ns,
        connection_id=connection_id,
        stream_type=stream_type,
    )
