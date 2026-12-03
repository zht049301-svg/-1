"""Label and experiment registry tests."""

from __future__ import annotations

from baq_hft.experiment import ExperimentRegistry, ExperimentSpec
from baq_hft.features import multi_level_obi, tbi_from_trades
from baq_hft.labels import forward_return, long_return, short_return


def test_labels() -> None:
    assert abs(forward_return(100, 101) - 0.01) < 1e-12
    assert long_return(100, 101, fee_bps=5) > 0
    assert short_return(101, 100, fee_bps=5) > 0


def test_tbi_q_nq() -> None:
    tbi_q, tbi_nq = tbi_from_trades([(2.0, 1.5, False), (1.0, 0.5, True)])
    assert tbi_q > 0
    assert tbi_nq > 0


def test_multi_level_obi() -> None:
    assert multi_level_obi([1, 2], [1, 1]) > 0


def test_registry_rejects_duplicate(tmp_path) -> None:
    registry = ExperimentRegistry(tmp_path / "registry.jsonl")
    spec = ExperimentSpec(
        "H02-001", "v1", "TBI predicts 10s return", "TBI_q/TBI_nq",
        "forward 10s", "capture-v1", "train/test", "20bps", "E1", "coverage<1",
    )
    assert registry.register(spec)
    assert not registry.register(spec)
    registry.record_result(
        "H02-001",
        result="NO-GO",
        artifact_hash="abc",
        attempt_count=1,
        failure_reason="coverage<1",
    )
    assert registry.outcomes("H02-001")[0]["result"] == "NO-GO"
    assert registry.verify() == []
