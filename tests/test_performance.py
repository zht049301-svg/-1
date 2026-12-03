"""Local performance benchmark shape tests."""

from __future__ import annotations

from baq_hft.performance import process_rss_bytes, run_benchmark, summarize_ns


def test_summarize_and_rss() -> None:
    summary = summarize_ns([1, 2, 3, 4])
    assert summary["samples"] == 4
    assert summary["throughput_per_second"] > 0
    assert process_rss_bytes() >= 0


def test_benchmark_reports_cpu_rss_and_long_run() -> None:
    result = run_benchmark(events=50, long_run_events=100)
    assert result["layers"]["long_run"]["events"] == 100
    assert result["layers"]["cpu"]["wall_ns"] > 0
    assert "start_bytes" in result["layers"]["rss"]
    assert result["coverage"]["cpu"] == "MEASURED"
    assert result["coverage"]["long_run_stability"] == "MEASURED"
