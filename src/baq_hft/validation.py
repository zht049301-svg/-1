"""IC, purged walk-forward splits, and block bootstrap (no scipy)."""

from __future__ import annotations

import math
import random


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
