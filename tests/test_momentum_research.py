"""Fixed daily momentum tests."""

from __future__ import annotations

from baq_hft.momentum_research import MomentumConfig, run_momentum, split_metrics


def rows() -> list[tuple[int, float, float, float, float, float, int]]:
    return [
        (i * 86_400_000, 100 + i, 101 + i, 99 + i, 100 + i, 1, i * 86_400_000)
        for i in range(30)
    ]


def test_momentum_uses_next_open_and_charges_once() -> None:
    result = run_momentum(rows(), config=MomentumConfig(lookback=20, notional_u=50))
    assert result["metrics"]["trade_count"] > 0
    first = result["trades"][0]
    assert first["entry"] == 121
    assert first["exit"] == 122
    assert abs(first["net_bps"] - (1 / 121 * 10_000 - 10)) < 1e-9
    periods = split_metrics(
        result["trades"],
        capital_u=100,
        train_end_ms=20 * 86_400_000,
        validation_end_ms=25 * 86_400_000,
    )
    assert periods["train"]["trade_count"] >= 0
    assert periods["holdout"]["trade_count"] >= 0
