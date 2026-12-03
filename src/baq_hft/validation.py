"""IC, purged walk-forward splits, block bootstrap and multiple testing.

The multiple-testing helpers are deliberately explicit approximations.  They
are research evidence, not a substitute for a pre-registered experiment.
"""

from __future__ import annotations

import math
import random
from statistics import NormalDist


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    for rank, index in enumerate(order, start=1):
        ranks[index] = float(rank)
    return ranks


def spearman_ic(feature: list[float], forward: list[float]) -> float:
    if len(feature) != len(forward):
        raise ValueError("feature/forward length mismatch")
    pairs = [
        (f, r)
        for f, r in zip(feature, forward)
        if math.isfinite(f) and math.isfinite(r)
    ]
    if len(pairs) < 3:
        return float("nan")
    xs = _ranks([pair[0] for pair in pairs])
    ys = _ranks([pair[1] for pair in pairs])
    mx = sum(xs) / len(xs)
    my = sum(ys) / len(ys)
    cov = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    vx = sum((x - mx) ** 2 for x in xs)
    vy = sum((y - my) ** 2 for y in ys)
    if vx == 0 or vy == 0:
        return float("nan")
    return cov / math.sqrt(vx * vy)


def purged_walk_forward(
    n: int,
    *,
    train_size: int,
    test_size: int,
    purge: int = 0,
    embargo: int = 0,
) -> list[tuple[range, range]]:
    if min(n, train_size, test_size) <= 0 or purge < 0 or embargo < 0:
        raise ValueError("invalid window sizes")
    folds = []
    start = 0
    while start + train_size + purge + test_size <= n:
        train = range(start, start + train_size)
        test_start = start + train_size + purge
        test = range(test_start, test_start + test_size)
        folds.append((train, test))
        start = test.stop + embargo
    return folds


def block_bootstrap_ci(
    values: list[float],
    *,
    block_size: int = 10,
    iterations: int = 1000,
    alpha: float = 0.05,
    seed: int = 20261204,
) -> tuple[float, float]:
    if not values or block_size <= 0 or iterations <= 0:
        raise ValueError("invalid bootstrap inputs")
    rng = random.Random(seed)
    means = []
    for _ in range(iterations):
        sample = []
        while len(sample) < len(values):
            start = rng.randrange(0, max(1, len(values) - block_size + 1))
            sample.extend(values[start : start + block_size])
        sample = sample[: len(values)]
        means.append(sum(sample) / len(sample))
    means.sort()
    low = means[int(alpha / 2 * (len(means) - 1))]
    high = means[int((1 - alpha / 2) * (len(means) - 1))]
    return low, high


def white_reality_check(
    strategy_returns: list[list[float]],
    *,
    block_size: int = 10,
    iterations: int = 1000,
    alpha: float = 0.05,
    seed: int = 20261204,
) -> dict:
    """Bootstrap max-mean test across a strategy family.

    Each inner list is one strategy's return series.  The null is that no
    strategy beats zero after family-wise max selection.  Blocks are sampled
    from common row indices so serial dependence is retained approximately.
    """
    if not strategy_returns or any(not series for series in strategy_returns):
        raise ValueError("strategy_returns must contain non-empty series")
    length = len(strategy_returns[0])
    if any(len(series) != length for series in strategy_returns):
        raise ValueError("all strategy series must have equal length")
    if block_size <= 0 or iterations <= 0 or length == 0:
        raise ValueError("invalid reality-check inputs")
    observed = max(sum(series) / length for series in strategy_returns)
    rng = random.Random(seed)
    maxima = []
    for _ in range(iterations):
        indices = []
        while len(indices) < length:
            start = rng.randrange(0, max(1, length - block_size + 1))
            indices.extend(range(start, min(length, start + block_size)))
        indices = indices[:length]
        maxima.append(
            max(sum(series[index] for index in indices) / length for series in strategy_returns)
        )
    exceed = sum(value >= observed for value in maxima)
    p_value = (1 + exceed) / (iterations + 1)
    return {
        "observed_max_mean": observed,
        "p_value": p_value,
        "alpha": alpha,
        "pass": p_value < alpha,
        "iterations": iterations,
        "block_size": block_size,
    }


def deflated_sharpe_ratio(
    observed_sharpe: float,
    *,
    trials: int,
    observations: int,
    skewness: float = 0.0,
    kurtosis: float = 3.0,
    trial_sharpe_variance: float | None = None,
) -> dict:
    """DSR using the expected maximum-Sharpe benchmark.

    When ``trial_sharpe_variance`` is supplied, the expected maximum uses the
    Bailey/López de Prado extreme-value expression.  Without it, the function
    returns a clearly labelled normal-quantile approximation.
    """
    if (
        trials < 1
        or observations < 2
        or kurtosis <= 0
        or (trial_sharpe_variance is not None and trial_sharpe_variance < 0)
    ):
        raise ValueError("invalid DSR inputs")
    if trials == 1:
        expected_max = 0.0
        approximation = False
    elif trial_sharpe_variance is not None:
        gamma = 0.5772156649015329
        z1 = NormalDist().inv_cdf(1 - 1 / trials)
        z2 = NormalDist().inv_cdf(1 - 1 / (trials * math.e))
        expected_max = math.sqrt(trial_sharpe_variance) * (
            (1 - gamma) * z1 + gamma * z2
        )
        approximation = False
    else:
        z = NormalDist().inv_cdf(1 - 1 / trials)
        expected_max = z * math.sqrt(1 / max(1, observations - 1))
        approximation = True
    variance_term = max(
        1e-12,
        1 - skewness * observed_sharpe + (kurtosis - 1) / 4 * observed_sharpe**2,
    )
    centered = (observed_sharpe - expected_max) * math.sqrt(
        max(1, observations - 1) / variance_term
    )
    probability = 0.5 * (1 + math.erf(centered / math.sqrt(2)))
    return {
        "observed_sharpe": observed_sharpe,
        "expected_max_under_null": expected_max,
        "deflated_probability": probability,
        "trials": trials,
        "observations": observations,
        "trial_sharpe_variance": trial_sharpe_variance,
        "approximation": approximation,
    }


def hansen_spa_style(
    strategy_returns: list[list[float]],
    *,
    block_size: int = 10,
    iterations: int = 1000,
    alpha: float = 0.05,
    seed: int = 20261204,
) -> dict:
    """Recentered block-bootstrap SPA-style screen.

    This is a transparent research implementation, not a claim of full
    replication of Hansen (2005).  It recenters clearly non-positive strategies
    at zero and studentizes means by their bootstrap standard errors.
    """
    if not strategy_returns or any(not series for series in strategy_returns):
        raise ValueError("strategy_returns must contain non-empty series")
    length = len(strategy_returns[0])
    if any(len(series) != length for series in strategy_returns):
        raise ValueError("all strategy series must have equal length")
    if block_size <= 0 or iterations <= 0 or length < 2:
        raise ValueError("invalid SPA inputs")
    means = [sum(series) / length for series in strategy_returns]
    variances = [
        sum((value - mean) ** 2 for value in series) / (length - 1)
        for series, mean in zip(strategy_returns, means)
    ]
    standard_errors = [
        math.sqrt(variance / length) if variance > 0 else 1e-12
        for variance in variances
    ]
    observed = max(
        mean / standard_error
        for mean, standard_error in zip(means, standard_errors)
    )
    centers = [max(mean, 0.0) for mean in means]
    rng = random.Random(seed)
    bootstrap_stats = []
    for _ in range(iterations):
        indices = []
        while len(indices) < length:
            start = rng.randrange(0, max(1, length - block_size + 1))
            indices.extend(range(start, min(length, start + block_size)))
        indices = indices[:length]
        boot = []
        for series, mean, center in zip(strategy_returns, means, centers):
            sample_mean = sum(series[index] for index in indices) / length
            sample_var = (
                sum((series[index] - sample_mean) ** 2 for index in indices)
                / max(1, length - 1)
            )
            se = math.sqrt(sample_var / length) if sample_var > 0 else 1e-12
            boot.append((sample_mean - center) / se)
        bootstrap_stats.append(max(boot))
    exceed = sum(value >= observed for value in bootstrap_stats)
    p_value = (1 + exceed) / (iterations + 1)
    return {
        "observed_max_studentized_mean": observed,
        "p_value": p_value,
        "alpha": alpha,
        "pass": p_value < alpha,
        "iterations": iterations,
        "block_size": block_size,
        "implementation": "SPA_STYLE_RECENTERED_BLOCK_BOOTSTRAP",
        "exact_hansen_2005": False,
    }


class TrainOnlyScaler:
    """Fit mean/std on training rows only; transform never refits."""

    def __init__(self) -> None:
        self.mean: float | None = None
        self.std: float | None = None

    def fit(self, values: list[float]) -> "TrainOnlyScaler":
        if len(values) < 2:
            raise ValueError("scaler requires at least two training values")
        self.mean = sum(values) / len(values)
        variance = sum((value - self.mean) ** 2 for value in values) / len(values)
        self.std = math.sqrt(variance)
        if not math.isfinite(self.std) or self.std <= 1e-12:
            raise ValueError("training standard deviation must be positive")
        return self

    def transform(self, values: list[float]) -> list[float]:
        if self.mean is None or self.std is None:
            raise RuntimeError("scaler must be fitted on training data first")
        return [(value - self.mean) / self.std for value in values]
