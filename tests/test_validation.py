"""Validation utilities tests."""

from __future__ import annotations

from baq_hft.validation import (
    block_bootstrap_ci,
    purged_walk_forward,
    spearman_ic,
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
