"""Controlled G0-D fault injection: disconnect, reconnect and book resync.

This is a local harness, not a claim that a live exchange disconnect occurred.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from baq_hft.events import DiffDepth
from baq_hft.feed import BookFeed
from baq_hft.mdg import CollectorStats, collect
from baq_hft.obr import BookState


class FakeSocket:
    def __init__(self, messages: list[str]) -> None:
        self.messages = messages

    async def recv(self) -> str:
        if self.messages:
            return self.messages.pop(0)
        await asyncio.sleep(10)
        return "{}"


class FlakyConnector:
    """Fail the first connection, then provide one valid message."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self, url: str):
        self.calls += 1
        call = self.calls
        socket = FakeSocket(
            [json.dumps({"stream": "btcusdt@depth@100ms", "data": {"e": "depthUpdate"}})]
        )

        class Context:
            async def __aenter__(self):
                if call == 1:
                    raise ConnectionError("controlled disconnect")
                return socket

            async def __aexit__(self, *exc):
                return False

        return Context()


def diff(U: int, u: int, pu: int, qty: float = 1.0) -> DiffDepth:
    return DiffDepth("BTCUSDT", 1, U, u, pu, ((99.0, qty),), ())


def run_resync() -> tuple[bool, dict]:
    first = (100, [(99.0, 1.0)], [(101.0, 1.0)])
    second = (200, [(99.0, 2.0)], [(101.0, 2.0)])
    feed = BookFeed("BTCUSDT", lambda: second)
    feed.start(first)
    feed.on_diff(diff(95, 105, 90))
    feed.on_diff(diff(110, 120, 109))
    resynced_state = feed.book.state.value
    feed.on_diff(diff(195, 205, 190))
    success = (
        feed.book.state is BookState.LIVE_VALID
        and feed.book.last_update_id == 205
        and feed.stats.gaps >= 1
        and feed.stats.resyncs >= 1
    )
    return success, {
        "state_after_resync": resynced_state,
        "final_state": feed.book.state.value,
        "last_update_id": feed.book.last_update_id,
        "gaps": feed.stats.gaps,
        "resyncs": feed.stats.resyncs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_g0")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)
    connector = FlakyConnector()
    stats = CollectorStats()
    messages = asyncio.run(
        collect(
            ["btcusdt@depth@100ms"],
            lambda event: None,
            seconds=0.2,
            connector=connector,
            stats=stats,
            max_reconnects=2,
        )
    )
    resync_ok, resync_metrics = run_resync()
    reconnect_ok = stats.reconnects >= 1 and stats.connections >= 1 and messages >= 1
    payload = {
        "kind": "CONTROLLED_FAULT_INJECTION",
        "reconnect_success": reconnect_ok,
        "resync_success": resync_ok,
        "collector": stats.to_dict(),
        "messages": messages,
        "resync": resync_metrics,
        "note": "local injected failure; not a live exchange disconnect",
    }
    out = Path(args.out) if args.out else Path(args.capture) / "g0_resync_evidence.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "reconnect": reconnect_ok, "resync": resync_ok}))
    return 0 if reconnect_ok and resync_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
