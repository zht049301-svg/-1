"""Raw and normalized event models for Binance USD-M public streams."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

SCHEMA_VERSION = "hft-event-v1"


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


def parse_diff_depth(payload: dict) -> DiffDepth:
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
    )


def parse_agg_trade(payload: dict) -> AggTrade:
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
    )
