"""Local performance measurements for the HFT research path.

These are local CPU/IO measurements.  They are not network latency, exchange
latency, throughput guarantees, or live trading capability.
"""

from __future__ import annotations

import math
import statistics
import time
import tracemalloc
from pathlib import Path
from shutil import rmtree
from tempfile import mkdtemp

from baq_hft.edl import ParquetEventStore
from baq_hft.events import DiffDepth, parse_diff_depth
from baq_hft.features import FeatureEngine
from baq_hft.obr import OrderBook
from baq_hft.replay import replay


def percentile(values: list[float], q: float) -> float:
    if not values:
        return float("nan")
    if not 0 <= q <= 1:
        raise ValueError("q must be in [0,1]")
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(q * len(ordered)) - 1))
    return ordered[index]


def summarize_ns(values: list[int]) -> dict:
    if not values:
        return {"samples": 0}
    floats = [float(value) for value in values]
    total = sum(values)
    return {
        "samples": len(values),
        "p50_ns": percentile(floats, 0.50),
        "p95_ns": percentile(floats, 0.95),
        "p99_ns": percentile(floats, 0.99),
        "p999_ns": percentile(floats, 0.999),
        "mean_ns": statistics.mean(values),
        "throughput_per_second": 1_000_000_000 * len(values) / max(total, 1),
    }


def _payload(price: str = "100.0", qty: str = "1.0") -> dict:
    return {
        "s": "BTCUSDT",
        "E": 1,
        "T": 1,
        "U": 1,
        "u": 2,
        "pu": 0,
        "b": [[price, qty]],
        "a": [["101.0", "1.0"]],
        "ps": "BTCUSDT",
        "st": 1,
    }


def _run_path(n: int) -> tuple[list[DiffDepth], OrderBook]:
    snapshot = (1000, [(100.0, 1.0)], [(101.0, 1.0)])
    diffs = []
    for index in range(n):
        if index == 0:
            U, u, pu = 995, 1005, 990
        else:
            U, u, pu = 1005 + index, 1005 + index, 1004 + index
        diffs.append(
            DiffDepth(
                "BTCUSDT",
                1_000 + index,
                U,
                u,
                pu,
                ((100.0, 1.0 + (index % 3)),),
                (),
            )
        )
    book = replay(snapshot, diffs, symbol="BTCUSDT")
    return diffs, book


def run_benchmark(
    *,
    events: int = 5_000,
    temp_dir: str | Path | None = None,
) -> dict:
    if events < 1:
        raise ValueError("events must be positive")
    parse_samples = []
    payload = _payload()
    for _ in range(events):
        started = time.perf_counter_ns()
        parse_diff_depth(payload)
        parse_samples.append(time.perf_counter_ns() - started)

    book_samples = []
    feature_samples = []
    book = OrderBook("BTCUSDT")
    book.start_buffering()
    book.apply_snapshot(1000, [(100.0, 1.0)], [(101.0, 1.0)])
    for index in range(events):
        U, u, pu = (995, 1005, 990) if index == 0 else (1005 + index, 1005 + index, 1004 + index)
        started = time.perf_counter_ns()
        book.apply_diff(U, u, pu, [(100.0, 1.0 + (index % 3))], [])
        book_samples.append(time.perf_counter_ns() - started)
        engine = FeatureEngine()
        started = time.perf_counter_ns()
        engine.update(book, 1_000_000_000 + index * 1_000_000)
        feature_samples.append(time.perf_counter_ns() - started)

    replay_samples = []
    diffs, _ = _run_path(max(1, events // 10))
    for _ in range(3):
        started = time.perf_counter_ns()
        replay((1000, [(100.0, 1.0)], [(101.0, 1.0)]), diffs, symbol="BTCUSDT")
        replay_samples.append(time.perf_counter_ns() - started)

    scratch = Path(temp_dir) if temp_dir else Path(mkdtemp(prefix="baq-hft-bench-"))
    try:
        store = ParquetEventStore(scratch)
        write_started = time.perf_counter_ns()
        store.write_diffs(diffs)
        store.manifest()
        write_ns = time.perf_counter_ns() - write_started
    finally:
        if temp_dir is None:
            rmtree(scratch, ignore_errors=True)

    tracemalloc.start()
    _run_path(max(1, events // 10))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return {
        "events": events,
        "layers": {
            "parse": summarize_ns(parse_samples),
            "book_update": summarize_ns(book_samples),
            "feature_update": summarize_ns(feature_samples),
            "replay_batch": summarize_ns(replay_samples),
            "parquet_write": {"samples": 1, "elapsed_ns": write_ns},
            "memory": {"peak_bytes": peak},
        },
        "limits": [
            "local CPU/IO only",
            "not network or exchange latency",
            "feature benchmark instantiates one engine per event and is a diagnostic upper bound",
            "parquet write includes manifest hashing",
        ],
        "coverage": {
            "single_message_parse": "MEASURED",
            "throughput": "MEASURED",
            "dual_connection_total": "NOT_MEASURED",
            "book_update": "MEASURED",
            "feature_compute": "MEASURED",
            "write": "MEASURED",
            "cpu": "NOT_MEASURED",
            "memory_peak": "MEASURED",
            "disk_write": "MEASURED",
            "replay_speed": "MEASURED",
            "long_run_stability": "NOT_MEASURED",
            "reconnect_time": "CONTROLLED_ONLY",
        },
    }


def report_markdown(result: dict) -> str:
    lines = [
        "# Local Performance Benchmark",
        "",
        f"- events: {result['events']}",
        "",
        "| layer | p50 ns | p95 ns | p99 ns | p99.9 ns | throughput/s |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, metrics in result["layers"].items():
        if "p50_ns" not in metrics:
            continue
        lines.append(
            f"| {name} | {metrics['p50_ns']:.0f} | {metrics['p95_ns']:.0f} | "
            f"{metrics['p99_ns']:.0f} | {metrics['p999_ns']:.0f} | "
            f"{metrics['throughput_per_second']:.0f} |"
        )
    lines += ["", "> Local measurements only; no claim about network or exchange latency.", ""]
    lines += ["## Coverage", "", "| item | status |", "|---|---|"]
    for name, status in result.get("coverage", {}).items():
        lines.append(f"| {name} | {status} |")
    lines.append("")
    return "\n".join(lines)
