"""G0-A..F data-quality evaluation for a stored capture.

The evaluator never invents a missing measurement.  A gate that needs receive
times or reconnect evidence returns ``UNKNOWN`` when the capture does not
contain it.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from baq_hft.edl import ParquetEventStore
from baq_hft.events import DiffDepth
from baq_hft.features import FeatureEngine, feature_digest
from baq_hft.obr import BookInvariantError, BookState, OrderBook, SequenceGap
from baq_hft.replay import book_digest, replay
from baq_hft.snapshot import parse_depth_snapshot


@dataclass(frozen=True)
class GateResult:
    gate: str
    status: str
    metrics: dict[str, Any]
    reasons: tuple[str, ...]

    def to_dict(self) -> dict:
        return asdict(self)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _status(ok: bool, unknown: bool = False) -> str:
    if unknown:
        return "UNKNOWN"
    return "PASS" if ok else "FAIL"


def _manifest_check(store: ParquetEventStore) -> tuple[bool, list[str], dict]:
    manifest_path = store.root / "manifest.json"
    if not manifest_path.exists():
        return False, ["events/manifest.json missing"], {}
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return False, [f"manifest unreadable: {exc}"], {}
    files = manifest.get("files", [])
    if not files:
        return False, ["manifest has no files"], manifest
    mismatches = []
    for item in files:
        path = store.root / item["path"]
        if not path.exists():
            mismatches.append(f"missing: {item['path']}")
        elif _sha256(path) != item.get("sha256"):
            mismatches.append(f"sha256 mismatch: {item['path']}")
    return not mismatches, mismatches, manifest


def _sequence_issues(
    snapshot_last_update_id: int, diffs: list[DiffDepth]
) -> tuple[list[str], list[DiffDepth]]:
    ordered = sorted(diffs, key=lambda diff: (diff.E, diff.U, diff.u))
    issues = []
    seen = set()
    last = snapshot_last_update_id
    valid = []
    for diff in ordered:
        key = (diff.E, diff.U, diff.u)
        if key in seen:
            issues.append(f"duplicate update range: {key}")
            continue
        seen.add(key)
        if diff.u < last:
            continue
        if not valid and not (diff.U <= last <= diff.u):
            issues.append(f"first diff {diff.U}..{diff.u} does not cover snapshot {last}")
            continue
        if valid and diff.pu != last:
            issues.append(f"pu {diff.pu} != previous u {last}")
        valid.append(diff)
        last = diff.u
    return issues, valid


def _time_metrics(diffs: list[DiffDepth]) -> tuple[str, dict, list[str]]:
    stamped = [diff for diff in diffs if diff.recv_wall_ns is not None]
    if not stamped:
        return "UNKNOWN", {"samples": 0}, ["receive timestamps absent; G0-C not measured"]
    skew_ms = [
        (diff.recv_wall_ns - diff.E * 1_000_000) / 1_000_000
        for diff in stamped
    ]
    skew_sorted = sorted(skew_ms)

    def quantile(q: float) -> float:
        index = min(len(skew_sorted) - 1, max(0, math.ceil(q * len(skew_sorted)) - 1))
        return skew_sorted[index]

    mono_disorder = 0
    last_mono = None
    for diff in stamped:
        if diff.recv_mono_ns is None:
            continue
        if last_mono is not None and diff.recv_mono_ns < last_mono:
            mono_disorder += 1
        last_mono = diff.recv_mono_ns
    metrics = {
        "samples": len(stamped),
        "skew_p50_ms": round(quantile(0.50), 4),
        "skew_p95_ms": round(quantile(0.95), 4),
        "skew_p99_ms": round(quantile(0.99), 4),
        "skew_min_ms": round(min(skew_ms), 4),
        "skew_max_ms": round(max(skew_ms), 4),
        "monotonic_disorders": mono_disorder,
        "threshold_p99_ms": 10_000.0,
        "status_note": "local receive skew; not exchange latency",
    }
    reasons = []
    if quantile(0.99) > 10_000:
        reasons.append("p99 receive skew exceeds local policy threshold")
    if mono_disorder:
        reasons.append("monotonic receive clock moved backwards")
    return _status(not reasons), metrics, reasons


def _feature_parity(
    snapshot: tuple[int, list[tuple[float, float]], list[tuple[float, float]]],
    valid_diffs: list[DiffDepth],
    symbol: str,
) -> tuple[str, dict, list[str]]:
    def run_once() -> tuple[str, int]:
        book = OrderBook(symbol)
        book.start_buffering()
        book.apply_snapshot(*snapshot)
        engine = FeatureEngine()
        count = 0
        for diff in valid_diffs:
            book.apply_diff(diff.U, diff.u, diff.pu, list(diff.bids), list(diff.asks))
            engine.update(book, diff.E * 1_000_000)
            count += 1
        return feature_digest(engine.vectors), count

    try:
        first_digest, first_count = run_once()
        second_digest, second_count = run_once()
    except (SequenceGap, BookInvariantError, ValueError) as exc:
        return "FAIL", {"error": str(exc)}, ["feature recomputation failed"]
    ok = first_digest == second_digest and first_count == second_count
    return _status(ok), {
        "vectors": first_count,
        "digest": first_digest,
        "repeat_digest": second_digest,
    }, [] if ok else ["feature digest is not reproducible"]


def evaluate_capture(
    capture_dir: str | Path,
    *,
    symbol: str = "BTCUSDT",
    raw_path: str | Path | None = None,
) -> dict:
    capture = Path(capture_dir)
    snapshot_path = capture / "snapshot.json"
    store = ParquetEventStore(capture / "events")
    diffs = store.read_diffs(symbol)
    trades = store.read_trades(symbol)
    if not snapshot_path.exists():
        raise FileNotFoundError(snapshot_path)
    snapshot = parse_depth_snapshot(
        json.loads(snapshot_path.read_text(encoding="utf-8"))
    )

    gates: list[GateResult] = []
    manifest_ok, manifest_issues, manifest = _manifest_check(store)
    raw_ok = False
    raw_metrics: dict[str, Any] = {}
    raw_reason = "raw archive not supplied; G0-A is not proven"
    raw_stream_counts: dict[str, int] = {}
    raw_connections: set[str] = set()
    raw_parse_ok = True
    if raw_path is not None:
        raw_file = Path(raw_path)
        raw_manifest = raw_file.parent / "raw_manifest.json"
        if not raw_manifest.exists():
            manifest_issues.append("raw_manifest.json missing")
        else:
            expected = json.loads(raw_manifest.read_text(encoding="utf-8"))
            raw_ok = _sha256(raw_file) == expected.get("sha256")
            raw_reason = "" if raw_ok else "raw archive sha256 mismatch"
            raw_metrics = {
                "raw_sha256": _sha256(raw_file),
                "raw_lines": expected.get("lines"),
                "raw_manifest_present": True,
                "raw_connections": [],
                "raw_stream_counts": {},
            }
            if not raw_ok:
                manifest_issues.append("raw archive sha256 mismatch")
            try:
                for line in raw_file.read_text(encoding="utf-8").splitlines():
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    stream = str(record.get("stream_type", "UNKNOWN"))
                    raw_stream_counts[stream] = raw_stream_counts.get(stream, 0) + 1
                    if record.get("connection_id"):
                        raw_connections.add(str(record["connection_id"]))
            except (OSError, json.JSONDecodeError) as exc:
                raw_parse_ok = False
                manifest_issues.append(f"raw JSONL parse failed: {exc}")
            raw_metrics["raw_connections"] = sorted(raw_connections)
            raw_metrics["raw_stream_counts"] = raw_stream_counts
    manifest_status = _status(
        manifest_ok and bool(diffs) and raw_ok and raw_parse_ok, False
    )
    if manifest_ok and bool(diffs) and (not raw_ok or not raw_parse_ok):
        manifest_status = "UNKNOWN"
    is_rpi_capture = bool(diffs and diffs[0].is_rpi)
    raw_depth_count = sum(
        count
        for stream, count in raw_stream_counts.items()
        if (
            "@rpiDepth" in stream
            if is_rpi_capture
            else "@depth" in stream and "@rpiDepth" not in stream
        )
    )
    raw_agg_count = sum(
        count for stream, count in raw_stream_counts.items() if "@aggTrade" in stream
    )
    normalized_coverage = (
        raw_depth_count >= len(diffs) and raw_agg_count >= len(trades)
        if raw_stream_counts
        else False
    )
    if raw_stream_counts and not normalized_coverage:
        manifest_status = "FAIL"
        manifest_issues.append(
            f"normalized events exceed raw: depth {len(diffs)}/{raw_depth_count}, "
            f"trades {len(trades)}/{raw_agg_count}"
        )
    gates.append(
        GateResult(
            "G0-A",
            manifest_status,
            {
                "diffs": len(diffs),
                "manifest_files": manifest.get("count", 0),
                "raw": raw_metrics,
                "normalized_diff_count": len(diffs),
                "normalized_trade_count": len(trades),
                "raw_depth_count": raw_depth_count,
                "raw_agg_trade_count": raw_agg_count,
            },
            tuple(manifest_issues + ([raw_reason] if raw_reason else [])),
        )
    )

    sequence_issues, valid_diffs = _sequence_issues(
        snapshot[0], diffs
    )
    book = None
    replay_digest = None
    if not sequence_issues:
        try:
            book = replay(snapshot, valid_diffs, symbol=symbol)
            replay_digest = book_digest(book)
        except (SequenceGap, BookInvariantError) as exc:
            sequence_issues.append(str(exc))
    book_ok = (
        book is not None
        and book.state is BookState.LIVE_VALID
        and not sequence_issues
    )
    gates.append(
        GateResult(
            "G0-B",
            _status(book_ok),
            {
                "state": book.state.value if book else "GAP",
                "last_update_id": book.last_update_id if book else None,
                "digest": replay_digest,
                "sequence_issues": len(sequence_issues),
            },
            tuple(sequence_issues),
        )
    )

    time_status, time_metrics, time_reasons = _time_metrics(diffs)
    gates.append(GateResult("G0-C", time_status, time_metrics, tuple(time_reasons)))

    gap_count = sum("gap" in issue.lower() for issue in sequence_issues)
    resync_evidence = capture / "g0_resync_evidence.json"
    resync_ok = False
    if resync_evidence.exists():
        try:
            evidence = json.loads(resync_evidence.read_text(encoding="utf-8"))
            resync_ok = bool(evidence.get("reconnect_success")) and bool(
                evidence.get("resync_success")
            )
        except (OSError, json.JSONDecodeError):
            resync_ok = False
    gates.append(
        GateResult(
            "G0-D",
            _status(gap_count == 0 and resync_ok, book is None or not resync_evidence.exists()),
            {
                "gaps": gap_count,
                "resync_evidence": str(resync_evidence) if resync_evidence.exists() else "not present",
                "reconnect_success": resync_ok,
            },
            ("no explicit reconnect/resync evidence; use fault-injection test for G0-D",)
            if not resync_ok
            else (),
        )
    )

    if book is None:
        replay_status = "FAIL"
        replay_metrics = {"error": "book did not reach LIVE_VALID"}
    else:
        try:
            second = replay(snapshot, valid_diffs, symbol=symbol)
            same = book_digest(book) == book_digest(second)
            replay_status = _status(same)
            replay_metrics = {
                "first_digest": book_digest(book),
                "second_digest": book_digest(second),
                "same": same,
            }
        except (SequenceGap, BookInvariantError) as exc:
            replay_status = "FAIL"
            replay_metrics = {"error": str(exc)}
    gates.append(GateResult("G0-E", replay_status, replay_metrics, ()))

    feature_status, feature_metrics, feature_reasons = _feature_parity(
        snapshot, valid_diffs, symbol
    )
    gates.append(
        GateResult("G0-F", feature_status, feature_metrics, tuple(feature_reasons))
    )

    overall = "PASS" if all(gate.status == "PASS" for gate in gates) else "FAIL"
    return {
        "capture": str(capture),
        "symbol": symbol,
        "overall": overall,
        "gates": [gate.to_dict() for gate in gates],
        "snapshot_last_update_id": snapshot[0],
        "diff_count": len(diffs),
        "status_note": "UNKNOWN/FAIL is not converted into a pass by this evaluator",
    }


def report_markdown(result: dict) -> str:
    evidence = Path(result["capture"]) / "g0_resync_evidence.json"
    evidence_note = "No resync evidence file was found."
    if evidence.exists():
        try:
            evidence_payload = json.loads(evidence.read_text(encoding="utf-8"))
            evidence_note = (
                f"G0-D evidence kind=`{evidence_payload.get('kind', 'UNKNOWN')}`; "
                "it is a controlled fault injection, not a live exchange disconnect."
            )
        except (OSError, json.JSONDecodeError):
            evidence_note = "G0-D evidence file is unreadable."
    lines = [
        "# G0 Data Quality Report",
        "",
        f"- capture: `{result['capture']}`",
        f"- symbol: `{result['symbol']}`",
        f"- overall: `{result['overall']}`",
        f"- snapshot lastUpdateId: `{result['snapshot_last_update_id']}`",
        f"- diff events: `{result['diff_count']}`",
        "",
        "| gate | status | summary |",
        "|---|---|---|",
    ]
    for gate in result["gates"]:
        summary = json.dumps(gate["metrics"], ensure_ascii=False, sort_keys=True)
        if gate["reasons"]:
            summary += " reasons=" + "; ".join(gate["reasons"])
        lines.append(f"| {gate['gate']} | {gate['status']} | {summary} |")
    lines += [
        "",
        "> G0-A records archive integrity; G0-C is receive-time skew, not exchange latency.",
        f"> {evidence_note}",
        "",
    ]
    return "\n".join(lines)
