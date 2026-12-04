"""IC, purged walk-forward splits, block bootstrap and multiple testing.

The multiple-testing helpers are deliberately explicit approximations.  They
are research evidence, not a substitute for a pre-registered experiment.
"""

from __future__ import annotations

import math
import random
from statistics import NormalDist

import numpy as np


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


def newey_west_long_run_variance(values: np.ndarray, lag: int | None = None) -> float:
    """Newey-West HAC long-run variance of the sample mean numerator.

    Returns ``omega^2`` such that ``omega^2 / T`` estimates ``Var(mean)``.
    The default lag follows the common ``4 * (T/100)^(2/9)`` rule.
    """
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size < 2:
        raise ValueError("newey-west variance requires a 1-D series of length >= 2")
    if not np.all(np.isfinite(array)):
        raise ValueError("newey-west variance requires finite values")
    n = int(array.size)
    if lag is None:
        lag = int(math.floor(4 * (n / 100) ** (2 / 9)))
    lag = max(0, min(int(lag), n - 1))
    centered = array - array.mean()
    gamma0 = float(centered @ centered / n)
    variance = gamma0
    for k in range(1, lag + 1):
        weight = 1.0 - k / (lag + 1.0)
        gamma_k = float(centered[k:] @ centered[:-k] / n)
        variance += 2.0 * weight * gamma_k
    return max(0.0, variance)


def politis_white_block_length(values: np.ndarray) -> float:
    """Politis-White (2004) automatic expected block length.

    This is a bounded implementation of the published rule: the
    autocorrelation cut-off uses ``2*sqrt(log10(n)/n)`` and the final block
    length is clipped to ``[1, min(3*sqrt(n), n/3)]``.  It is used only to
    set the stationary-bootstrap mean block length, not as a test result.
    """
    array = np.asarray(values, dtype=float)
    if array.ndim != 1 or array.size < 8:
        return 1.0
    if not np.all(np.isfinite(array)):
        raise ValueError("block length requires finite values")
    n = int(array.size)
    centered = array - array.mean()
    sigma2 = float(centered @ centered / n)
    if sigma2 <= 1e-24:
        return 1.0
    b_max = max(1.0, min(3.0 * math.sqrt(n), n / 3.0))
    kn = max(5, int(math.ceil(math.log10(n))))
    m_max = int(math.ceil(math.sqrt(n))) + kn
    cutoff = 2.0 * math.sqrt(math.log10(n) / n)
    acf = np.correlate(centered, centered, mode="full")[n - 1 :] / (n * sigma2)
    acf = np.clip(acf, -1.0, 1.0)
    m = 0
    for candidate in range(1, max(2, m_max)):
        window = acf[candidate + 1 : candidate + 1 + kn]
        if window.size and np.all(np.abs(window) < cutoff):
            m = candidate
            break
    if m == 0:
        m = max(1, int(math.ceil(math.sqrt(n))))
    big_m = min(2 * m, n - 1)
    g = 0.0
    for k in range(1, big_m + 1):
        t = k / big_m
        lam = 1.0 if t <= 0.5 else 2.0 * (1.0 - t)
        # G uses autocovariances (not unit-free autocorrelations) so that the
        # ratio 2*G^2/D is dimensionless.
        g += lam * k * acf[k] * sigma2
    if g <= 0:
        return 1.0
    d = 4.0 / 3.0 * sigma2**2
    block = (2.0 * g**2 / d) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    return float(min(max(1.0, block), b_max))


def stationary_bootstrap_indices(
    length: int, block_probability: float, rng: np.random.Generator
) -> np.ndarray:
    """Politis-Romano stationary bootstrap index draw (mean block 1/p).

    Vectorized: draw all geometric block lengths and starts up front, then
    build the wrapped index sequence with ``repeat``/``cumsum``.
    """
    if length <= 0:
        raise ValueError("length must be positive")
    if not 0.0 < block_probability <= 1.0:
        raise ValueError("block_probability must be in (0, 1]")
    lengths = rng.geometric(block_probability, size=length).astype(np.int64)
    cumulative = np.cumsum(lengths)
    blocks = int(np.searchsorted(cumulative, length) + 1)
    lengths = lengths[:blocks]
    starts = rng.integers(0, length, size=blocks)
    offsets = np.repeat(
        starts - np.concatenate(([0], np.cumsum(lengths)[:-1])), lengths
    )
    positions = np.arange(int(lengths.sum()), dtype=np.int64)
    return ((offsets + positions) % length)[:length].astype(np.int64)


def stationary_kernel_weights(length: int, block_size: float) -> np.ndarray:
    """Autocovariance weights implied by the stationary bootstrap.

    Politis-Romano weighting: ``w_i = (1-i/T) rho^i + (i/T) rho^(T-i)`` with
    ``rho = 1 - 1/block_size``.  These weights are symmetric, so the circular
    autocovariances used by :func:`_stationary_long_run_variance` give the same
    sum as the non-circular estimator.
    """
    if length < 2:
        raise ValueError("length must be >= 2")
    if block_size < 1.0:
        raise ValueError("block_size must be >= 1")
    rho = 1.0 - 1.0 / float(block_size)
    lags = np.arange(length, dtype=float)
    return (1.0 - lags / length) * rho**lags + (lags / length) * rho ** (
        length - lags
    )


def _long_run_variance(sample: np.ndarray, weights: np.ndarray) -> np.ndarray:
    """Kernel long-run variance of each column (circular autocovariances)."""
    array = np.asarray(sample, dtype=float)
    if array.ndim != 2 or weights.ndim != 1:
        raise ValueError("sample must be 2-D and weights 1-D")
    observations = array.shape[0]
    if weights.size != observations:
        raise ValueError("weights length must match the sample")
    centered = array - array.mean(axis=0, keepdims=True)
    spectrum = np.fft.rfft(centered, axis=0)
    autocovariance = (
        np.fft.irfft(spectrum * np.conj(spectrum), n=observations, axis=0)
        / observations
    )
    return np.maximum(
        autocovariance[0] + 2.0 * (weights[1:] @ autocovariance[1:]), 0.0
    )


def hansen_spa_exact(
    strategy_returns: list[list[float]] | np.ndarray,
    *,
    benchmark_returns: list[float] | np.ndarray | None = None,
    iterations: int = 2000,
    alpha: float = 0.05,
    seed: int = 20261204,
    block_length: float | None = None,
) -> dict:
    """Hansen (2005) SPA test with stationary bootstrap.

    Implements the studentized SPA statistic
    ``max(0, max_k mean(d_k) / se_k)`` where ``d_k`` is the
    strategy-minus-benchmark series and ``se_k`` is the square root of the
    stationary-bootstrap kernel long-run variance divided by ``T``.

    The bootstrap re-estimates ``se`` inside every replication and applies
    Hansen's three recentering rules:

    * lower: ``g_k = max(0, mean_k)``
    * consistent: ``g_k = mean_k`` when ``mean_k >= -se_k*sqrt(2*log(log T))``,
      otherwise ``0`` (the recommended p-value)
    * upper: ``g_k = mean_k``

    Block length defaults to the Politis-White (2004) rule.  The procedure
    follows Hansen (2005) and the reference implementation in ``arch``; it is
    a research test and does not model execution costs or capacity.

    Scope: this reproduces the published SPA procedure as a research test.
    It does not model transaction costs, capacity or live execution.
    """
    matrix = np.asarray(strategy_returns, dtype=float)
    if matrix.ndim != 2 or matrix.shape[0] == 0 or matrix.shape[1] < 8:
        raise ValueError("strategy_returns must be a K x T matrix with T >= 8")
    if not np.all(np.isfinite(matrix)):
        raise ValueError("strategy_returns must be finite")
    if iterations <= 0 or not 0.0 < alpha < 1.0:
        raise ValueError("invalid SPA iterations/alpha")
    strategies, observations = matrix.shape
    if benchmark_returns is None:
        excess = matrix
    else:
        bench = np.asarray(benchmark_returns, dtype=float)
        if bench.ndim != 1 or bench.size != observations:
            raise ValueError("benchmark length mismatch")
        if not np.all(np.isfinite(bench)):
            raise ValueError("benchmark must be finite")
        excess = matrix - bench
    means = excess.mean(axis=1)
    if block_length is None:
        # Median across strategies is robust to a single series where the
        # Politis-White quiet-zone search falls back to a noisy long block.
        expected_block = float(
            np.median([politis_white_block_length(row) for row in excess])
        )
    else:
        expected_block = float(block_length)
    expected_block = max(
        1.0,
        min(expected_block, 3.0 * math.sqrt(observations), observations / 2.0),
    )
    block_probability = 1.0 / expected_block
    weights = stationary_kernel_weights(observations, expected_block)
    full_variance = _long_run_variance(excess.T, weights)
    floor = np.finfo(float).eps * max(1.0, float(full_variance.max()))
    standard_errors = np.sqrt(np.maximum(full_variance, floor) / observations)
    observed = float(max(0.0, float((means / standard_errors).max())))
    threshold = -standard_errors * math.sqrt(2.0 * math.log(math.log(observations)))
    valid = means >= threshold
    upper_center = means.copy()
    consistent_center = means.copy()
    consistent_center[~valid] = 0.0
    lower_center = np.maximum(means, 0.0)
    centers = {
        "lower": lower_center,
        "consistent": consistent_center,
        "upper": upper_center,
    }
    rng = np.random.default_rng(seed)
    exceed = {key: 0 for key in centers}
    for _ in range(iterations):
        indices = stationary_bootstrap_indices(observations, block_probability, rng)
        sample = excess[:, indices].T
        boot_means = sample.mean(axis=0)
        boot_variance = _long_run_variance(sample, weights)
        degenerate = boot_variance <= floor
        boot_variance = np.where(degenerate, full_variance, boot_variance)
        boot_se = np.sqrt(np.maximum(boot_variance, floor) / observations)
        for key, center in centers.items():
            stats = (boot_means - center) / boot_se
            if float(stats.max()) > observed:
                exceed[key] += 1
    p_values = {
        key: (1.0 + count) / (iterations + 1.0) for key, count in exceed.items()
    }
    return {
        "statistic": observed,
        "p_value": p_values["consistent"],
        "p_value_lower": p_values["lower"],
        "p_value_consistent": p_values["consistent"],
        "p_value_upper": p_values["upper"],
        "alpha": alpha,
        "pass": p_values["consistent"] < alpha,
        "strategies": int(strategies),
        "observations": int(observations),
        "iterations": int(iterations),
        "expected_block_length": expected_block,
        "valid_strategies": int(valid.sum()),
        "mean_excess": means.tolist(),
        "standard_error": standard_errors.tolist(),
        "implementation": "HANSEN_2005_SPA_STATIONARY_BOOTSTRAP",
        "exact_hansen_2005": True,
        "benchmark": "zero" if benchmark_returns is None else "supplied",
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
