"""Local performance measurements for the HFT research path.

These are local CPU/IO measurements.  They are not network latency, exchange
latency, throughput guarantees, or live trading capability.
"""

from __future__ import annotations

import ctypes
import math
import os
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


def process_rss_bytes() -> int:
    """Return current process RSS when the platform exposes it."""
    if os.name == "nt":
        class ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        get_current_process = ctypes.windll.kernel32.GetCurrentProcess
        get_process_memory_info = ctypes.windll.psapi.GetProcessMemoryInfo
        if get_process_memory_info(
            get_current_process(), ctypes.byref(counters), counters.cb
        ):
            return int(counters.WorkingSetSize)
        return 0
    try:
        with open("/proc/self/status", encoding="utf-8") as handle:
            for line in handle:
                if line.startswith("VmRSS:"):
                    return int(line.split()[1]) * 1024
    except OSError:
        return 0
    return 0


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
    long_run_events: int = 2_000,
    temp_dir: str | Path | None = None,
) -> dict:
    if events < 1 or long_run_events < 1:
        raise ValueError("events must be positive")
    rss_start = process_rss_bytes()
    wall_start = time.perf_counter_ns()
    cpu_start = time.process_time_ns()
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

    long_start = time.perf_counter_ns()
    long_cpu_start = time.process_time_ns()
    long_book = OrderBook("BTCUSDT")
    long_book.start_buffering()
    long_book.apply_snapshot(1000, [(100.0, 1.0)], [(101.0, 1.0)])
    long_engine = FeatureEngine()
    for index in range(long_run_events):
        U, u, pu = (
            (995, 1005, 990)
            if index == 0
            else (1005 + index, 1005 + index, 1004 + index)
        )
        long_book.apply_diff(U, u, pu, [(100.0, 1.0 + (index % 3))], [])
        long_engine.update(long_book, 1_000_000_000 + index * 1_000_000)
    long_elapsed = time.perf_counter_ns() - long_start
    long_cpu = time.process_time_ns() - long_cpu_start
    rss_end = process_rss_bytes()
    wall_elapsed = time.perf_counter_ns() - wall_start
    cpu_elapsed = time.process_time_ns() - cpu_start
    return {
        "events": events,
        "layers": {
            "parse": summarize_ns(parse_samples),
            "book_update": summarize_ns(book_samples),
            "feature_update": summarize_ns(feature_samples),
            "replay_batch": summarize_ns(replay_samples),
            "parquet_write": {"samples": 1, "elapsed_ns": write_ns},
            "long_run": {
                "events": long_run_events,
                "elapsed_ns": long_elapsed,
                "cpu_ns": long_cpu,
                "throughput_per_second": long_run_events * 1_000_000_000 / max(long_elapsed, 1),
            },
            "cpu": {
                "wall_ns": wall_elapsed,
                "process_ns": cpu_elapsed,
                "utilization_ratio": cpu_elapsed / max(wall_elapsed, 1),
            },
            "rss": {
                "start_bytes": rss_start,
                "end_bytes": rss_end,
            },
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
            "cpu": "MEASURED",
            "memory_peak": "MEASURED",
            "disk_write": "MEASURED",
            "replay_speed": "MEASURED",
            "long_run_stability": "MEASURED",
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
