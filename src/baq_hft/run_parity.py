"""Compare streaming BookFeed/FeatureEngine with direct replay."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from baq_hft.edl import ParquetEventStore
from baq_hft.events import DiffDepth
from baq_hft.features import FeatureEngine, feature_digest
from baq_hft.feed import BookFeed
from baq_hft.obr import BookInvariantError, OrderBook, SequenceGap
from baq_hft.replay import book_digest, replay
from baq_hft.snapshot import parse_depth_snapshot


def ordered_diffs(diffs: list[DiffDepth], order: str) -> list[DiffDepth]:
    if order == "event":
        return sorted(diffs, key=lambda diff: (diff.E, diff.U, diff.u))
    if order == "arrival":
        return sorted(
            diffs,
            key=lambda diff: (
                diff.recv_wall_ns if diff.recv_wall_ns is not None else diff.E * 1_000_000,
                diff.recv_mono_ns if diff.recv_mono_ns is not None else 0,
                diff.U,
            ),
        )
    raise ValueError("order must be event or arrival")


def streaming_path(
    snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]],
    diffs: list[DiffDepth],
    symbol: str,
) -> dict:
    feed = BookFeed(
        symbol,
        lambda: snapshot,
        allow_resync=False,
    )
    feed.start(snapshot)
    engine = FeatureEngine()
    applied = 0
    for diff in diffs:
        if not feed.on_diff(diff):
            continue
        if feed.book.state.value == "LIVE_VALID" and feed.book.bids and feed.book.asks:
            engine.update(feed.book, diff.E * 1_000_000)
            applied += 1
    return {
        "state": feed.book.state.value,
        "last_update_id": feed.book.last_update_id,
        "book_digest": book_digest(feed.book),
        "feature_digest": feature_digest(engine.vectors),
        "vectors": len(engine.vectors),
        "applied": applied,
        "gaps": feed.stats.gaps,
    }


def direct_path(
    snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]],
    diffs: list[DiffDepth],
    symbol: str,
    *,
    order: str = "event",
) -> dict:
    book = replay(snapshot, diffs, order=order, symbol=symbol)
    engine = FeatureEngine()
    live = OrderBook(symbol)
    live.start_buffering()
    live.apply_snapshot(*snapshot)
    applied = 0
    for diff in diffs:
        live.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
        if live.state.value == "LIVE_VALID" and live.bids and live.asks:
            engine.update(live, diff.E * 1_000_000)
            applied += 1
    return {
        "state": book.state.value,
        "last_update_id": book.last_update_id,
        "book_digest": book_digest(book),
        "feature_digest": feature_digest(engine.vectors),
        "vectors": len(engine.vectors),
        "applied": applied,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", default="data/capture_60s")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--order", choices=("event", "arrival"), default="event")
    parser.add_argument("--out", default="reports/parity_60s.json")
    args = parser.parse_args(argv)
    capture = Path(args.capture)
    snapshot = parse_depth_snapshot(
        json.loads((capture / "snapshot.json").read_text(encoding="utf-8"))
    )
    diffs = ordered_diffs(
        ParquetEventStore(capture / "events").read_diffs(args.symbol),
        args.order,
    )
    errors = []
    try:
        streaming = streaming_path(snapshot, diffs, args.symbol)
        direct = direct_path(snapshot, diffs, args.symbol, order=args.order)
    except (SequenceGap, BookInvariantError, ValueError) as exc:
        streaming = {"error": str(exc)}
        direct = {"error": str(exc)}
        errors.append(str(exc))
    same = (
        streaming.get("state") == direct.get("state")
        and streaming.get("last_update_id") == direct.get("last_update_id")
        and streaming.get("book_digest") == direct.get("book_digest")
        and streaming.get("feature_digest") == direct.get("feature_digest")
    )
    payload = {
        "capture": str(capture),
        "symbol": args.symbol,
        "order": args.order,
        "streaming": streaming,
        "direct": direct,
        "same": same,
        "status": "PASS" if same else "DIVERGED",
        "errors": errors,
        "note": "same-order parity; arrival order is diagnostic, not exchange order",
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"out": str(out), "same": same, "status": payload["status"]}))
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
