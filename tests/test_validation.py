"""Validation utilities tests."""

from __future__ import annotations

import numpy as np
import pytest

from baq_hft.validation import (
    TrainOnlyScaler,
    block_bootstrap_ci,
    deflated_sharpe_ratio,
    hansen_spa_exact,
    hansen_spa_style,
    newey_west_long_run_variance,
    politis_white_block_length,
    purged_walk_forward,
    spearman_ic,
    stationary_bootstrap_indices,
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


def test_newey_west_recovers_iid_variance() -> None:
    rng = np.random.default_rng(7)
    sample = rng.normal(0.0, 2.0, size=20_000)
    variance = newey_west_long_run_variance(sample, lag=0)
    assert abs(variance - 4.0) < 0.3


def test_politis_white_block_length_bounds_and_persistence() -> None:
    rng = np.random.default_rng(11)
    white = rng.normal(size=2_000)
    assert 1.0 <= politis_white_block_length(white) <= 3.0 * np.sqrt(2_000)
    persistent = np.empty(2_000)
    persistent[0] = rng.normal()
    for index in range(1, persistent.size):
        persistent[index] = 0.9 * persistent[index - 1] + rng.normal(scale=0.1)
    assert politis_white_block_length(persistent) > politis_white_block_length(white)
    assert politis_white_block_length(np.full(64, 3.0)) == 1.0


def test_stationary_bootstrap_indices_are_in_range() -> None:
    rng = np.random.default_rng(3)
    indices = stationary_bootstrap_indices(500, 0.1, rng)
    assert indices.shape == (500,)
    assert indices.min() >= 0
    assert indices.max() < 500
    assert len(set(indices.tolist())) > 1


def test_hansen_spa_exact_reproducible_and_well_formed() -> None:
    rng = np.random.default_rng(5)
    family = rng.normal(0.0, 0.01, size=(4, 400))
    first = hansen_spa_exact(family, iterations=200, seed=99)
    second = hansen_spa_exact(family, iterations=200, seed=99)
    assert first["p_value"] == second["p_value"]
    assert first["exact_hansen_2005"] is True
    assert 0.0 <= first["p_value_lower"] <= 1.0
    assert 0.0 <= first["p_value"] <= 1.0
    assert 0.0 <= first["p_value_upper"] <= 1.0
    assert first["p_value_lower"] <= first["p_value_consistent"]
    assert first["p_value_consistent"] <= first["p_value_upper"]
    assert first["statistic"] >= 0.0


def test_hansen_spa_exact_zero_benchmark_matches_none() -> None:
    series = [[0.001, 0.002, -0.001, 0.003] * 30]
    without = hansen_spa_exact(series, iterations=100, seed=17)
    with_zero = hansen_spa_exact(
        series, benchmark_returns=[0.0] * 120, iterations=100, seed=17
    )
    assert without["p_value"] == with_zero["p_value"]
    assert without["statistic"] == pytest.approx(with_zero["statistic"])


def test_hansen_spa_exact_null_size_is_controlled() -> None:
    rng = np.random.default_rng(2026)
    rejections = 0
    replications = 40
    for _ in range(replications):
        family = rng.normal(0.0, 0.01, size=(6, 200))
        result = hansen_spa_exact(family, iterations=150, seed=int(rng.integers(1, 10**6)))
        rejections += int(result["pass"])
    assert rejections <= 8


def test_hansen_spa_exact_detects_strong_signal() -> None:
    rng = np.random.default_rng(31)
    noise = rng.normal(0.0, 0.005, size=(5, 300))
    noise[2] += 0.004
    result = hansen_spa_exact(noise, iterations=400, seed=8)
    assert result["pass"] is True
    assert result["p_value"] < 0.05


def test_hansen_spa_exact_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        hansen_spa_exact([[0.0] * 7])
    with pytest.raises(ValueError):
        hansen_spa_exact([[0.0] * 20, [0.0] * 19])
    with pytest.raises(ValueError):
        hansen_spa_exact([[0.0] * 20], benchmark_returns=[0.0] * 10)
