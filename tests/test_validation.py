"""Validation utilities tests."""

from __future__ import annotations

from baq_hft.validation import (
    TrainOnlyScaler,
    block_bootstrap_ci,
    deflated_sharpe_ratio,
    hansen_spa_style,
    purged_walk_forward,
    spearman_ic,
    white_reality_check,
)


def test_spearman_perfect() -> None:
    assert abs(spearman_ic([1, 2, 3, 4], [10, 20, 30, 40]) - 1.0) < 1e-12
    assert abs(spearman_ic([1, 2, 3, 4], [40, 30, 20, 10]) + 1.0) < 1e-12


def test_purged_walk_forward() -> None:
    folds = purged_walk_forward(120, train_size=40, test_size=10, purge=5, embargo=2)
    assert folds
    train, test = folds[0]
    assert train == range(0, 40)
    assert test == range(45, 55)
    assert folds[1][0].start == 57


def test_block_bootstrap_constant() -> None:
    low, high = block_bootstrap_ci([1.0] * 100, block_size=10, iterations=100)
    assert low == high == 1.0


def test_reality_check_and_dsr_are_reproducible() -> None:
    first = white_reality_check(
        [[0.1, 0.2, 0.0, 0.3] * 10, [0.0, -0.1, 0.1, 0.0] * 10],
        block_size=3,
        iterations=100,
    )
    second = white_reality_check(
        [[0.1, 0.2, 0.0, 0.3] * 10, [0.0, -0.1, 0.1, 0.0] * 10],
        block_size=3,
        iterations=100,
    )
    assert first == second
    dsr = deflated_sharpe_ratio(1.0, trials=10, observations=100)
    assert 0.0 <= dsr["deflated_probability"] <= 1.0
    exact = deflated_sharpe_ratio(
        1.0,
        trials=10,
        observations=100,
        trial_sharpe_variance=0.25,
    )
    assert exact["approximation"] is False


def test_spa_style_detects_strong_family() -> None:
    weak = hansen_spa_style(
        [[0.0, 0.0, 0.0, 0.0] * 10, [-0.1, -0.1, -0.1, -0.1] * 10],
        block_size=3,
        iterations=200,
    )
    strong = hansen_spa_style(
        [[1.0, 1.1, 1.2, 0.9] * 10, [0.0, 0.0, 0.0, 0.0] * 10],
        block_size=3,
        iterations=200,
    )
    assert weak["pass"] is False
    assert strong["pass"] is True


def test_scaler_is_fit_on_train_only() -> None:
    scaler = TrainOnlyScaler().fit([0.0, 2.0])
    transformed = scaler.transform([0.0, 2.0, 1000.0])
    assert transformed[0] == -1.0
    assert transformed[1] == 1.0
    assert transformed[2] > 900
