"""Register the completed evidence and the not-yet-run Maker branch.

The Taker entry is explicitly retrospective: the cost precheck existed before
the V1.0.1 registry file.  It must not be described as a prospective
pre-registration.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from baq_hft.experiment import ExperimentRegistry, ExperimentSpec


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", default="reports/experiments.jsonl")
    parser.add_argument("--cost", default="reports/cost_precheck.json")
    parser.add_argument("--verdict", default="P4_VERDICT.md")
    parser.add_argument("--paper", default="reports/forward_paper.json")
    parser.add_argument("--execution-sim", default="reports/execution_sim_60s.json")
    parser.add_argument("--paper-60s", default="reports/forward_paper_60s.json")
    parser.add_argument("--maker", default="reports/maker_study_60s.json")
    args = parser.parse_args(argv)
    registry = ExperimentRegistry(Path(args.registry))
    taker = ExperimentSpec(
        experiment_id="TAKER-5-60S-V1",
        version="1.0.1",
        hypothesis="BTCUSDT 5/10/30/60s taker round trips cover 20bps costs",
        feature_spec="H01/H02 and forward labels",
        label_spec="executable bid/ask returns, fees and slippage accounted once",
        data_version="BTCUSDT 30d 1m; sqrt-time scale INFERRED",
        split_spec="cost feasibility precheck; no parameter search",
        cost_model="5bps fee + 5bps slippage per side + spread",
        execution_model="E1 taker at visible bid/ask",
        kill_criteria="CostCoverage < 1.0 or non-positive net return",
        status="RETROSPECTIVE_REGISTRATION",
    )
    maker = ExperimentSpec(
        experiment_id="MAKER-QUEUE-V1",
        version="1.0.1",
        hypothesis="passive maker can survive queue, adverse selection and 50U constraints",
        feature_spec="H01/H02/H04 plus RPI separation",
        label_spec="maker fill conditional on queue-ahead and trade-at-price",
        data_version="requires L2/L3-like queue and forward samples",
        split_spec="purged walk-forward; no reuse of Taker sample for promotion",
        cost_model="maker fee + adverse selection + funding",
        execution_model="E3 queue model, research only",
        kill_criteria="insufficient queue evidence or net<=0 after conservative queue",
        status="PRE_REGISTERED_NOT_RUN",
    )
    paper = ExperimentSpec(
        experiment_id="NO-TRADE-PAPER-V1",
        version="1.0.1",
        hypothesis="control: no order under Taker NO-GO",
        feature_spec="H01-H09 observational only",
        label_spec="none",
        data_version="BTCUSDT 5s public capture",
        split_spec="short forward control run",
        cost_model="20bps taker gate",
        execution_model="E4 local Paper, no order module",
        kill_criteria="any fill or missing safety boundary",
        status="CONTROL_ONLY",
    )
    latency_sim = ExperimentSpec(
        experiment_id="TAKER-LATENCY-SIM-V1",
        version="1.0.1",
        hypothesis="t+latency E1 taker round trip remains non-negative",
        feature_spec="no signal; path diagnostic",
        label_spec="visible-depth VWAP entry/exit at selected latency",
        data_version="BTCUSDT 60s public capture",
        split_spec="single path; not a holdout",
        cost_model="5bps taker fee per side, 0bps fixed slippage",
        execution_model="E1 depth-walk with quote_at_latency",
        kill_criteria="net_bps <= 0 for any latency scenario",
        status="RETROSPECTIVE_REGISTRATION",
    )
    paper_60s = ExperimentSpec(
        experiment_id="NO-TRADE-PAPER-60S-V1",
        version="1.0.1",
        hypothesis="control: no order under Taker NO-GO for 60s capture",
        feature_spec="H01-H09 observational only",
        label_spec="none",
        data_version="BTCUSDT 60s public capture",
        split_spec="short forward control run",
        cost_model="20bps taker gate",
        execution_model="E4 local Paper, no order module",
        kill_criteria="any fill or missing safety boundary",
        status="CONTROL_ONLY",
    )
    all_registered = True
    for spec in (taker, maker, paper, latency_sim, paper_60s):
        registry.register(spec)
        all_registered = all_registered and any(
            item.get("spec", {}).get("experiment_id") == spec.experiment_id
            for item in registry.entries()
        )
    existing = {
        (item.get("experiment_id"), item.get("result"))
        for item in registry.outcomes()
    }
    if Path(args.cost).exists() and ("TAKER-5-60S-V1", "NO-GO") not in existing:
        registry.record_result(
            "TAKER-5-60S-V1",
            result="NO-GO",
            artifact_hash=digest(Path(args.cost)),
            attempt_count=4,
            failure_reason="all 5/10/30/60s CostCoverage < 1",
            researcher_decision_log="Do not rescue Taker by lowering thresholds or leverage",
        )
    if Path(args.verdict).exists() and ("TAKER-5-60S-V1", "VERDICT") not in existing:
        registry.record_result(
            "TAKER-5-60S-V1",
            result="VERDICT",
            artifact_hash=digest(Path(args.verdict)),
            attempt_count=4,
            researcher_decision_log="P4.5 released NO-GO",
        )
    if (
        Path(args.verdict).exists()
        and ("TAKER-5-60S-V1", "VERDICT_60S") not in existing
    ):
        registry.record_result(
            "TAKER-5-60S-V1",
            result="VERDICT_60S",
            artifact_hash=digest(Path(args.verdict)),
            attempt_count=4,
            researcher_decision_log="60s latency-aware E1 remains negative",
        )
    if (
        Path(args.paper).exists()
        and ("NO-TRADE-PAPER-V1", "NO_TRADE_CONTROL_PASS") not in existing
    ):
        registry.record_result(
            "NO-TRADE-PAPER-V1",
            result="NO_TRADE_CONTROL_PASS",
            artifact_hash=digest(Path(args.paper)),
            attempt_count=1,
            researcher_decision_log="33 decisions, 0 trades",
        )
    if (
        Path(args.execution_sim).exists()
        and ("TAKER-LATENCY-SIM-V1", "NO-GO") not in existing
    ):
        registry.record_result(
            "TAKER-LATENCY-SIM-V1",
            result="NO-GO",
            artifact_hash=digest(Path(args.execution_sim)),
            attempt_count=4,
            failure_reason="all four latency scenarios net negative",
            researcher_decision_log="single-path diagnostic, not a strategy edge",
        )
    if (
        Path(args.paper_60s).exists()
        and ("NO-TRADE-PAPER-60S-V1", "NO_TRADE_CONTROL_PASS") not in existing
    ):
        registry.record_result(
            "NO-TRADE-PAPER-60S-V1",
            result="NO_TRADE_CONTROL_PASS",
            artifact_hash=digest(Path(args.paper_60s)),
            attempt_count=1,
            researcher_decision_log="570 decisions, 0 trades",
        )
    if (
        Path(args.maker).exists()
        and ("MAKER-QUEUE-V1", "INSUFFICIENT_EVIDENCE") not in existing
    ):
        registry.record_result(
            "MAKER-QUEUE-V1",
            result="INSUFFICIENT_EVIDENCE",
            artifact_hash=digest(Path(args.maker)),
            attempt_count=1,
            failure_reason="L2 queue position not recoverable; single rising path",
            researcher_decision_log="Do not promote E3 probe; needs queue calibration and out-of-sample data",
        )
    if (
        Path(args.maker).exists()
        and ("MAKER-QUEUE-V1", "INSUFFICIENT_EVIDENCE_60S") not in existing
    ):
        registry.record_result(
            "MAKER-QUEUE-V1",
            result="INSUFFICIENT_EVIDENCE_60S",
            artifact_hash=digest(Path(args.maker)),
            attempt_count=1,
            failure_reason="single rising path; path buy-hold baseline +173bps dominates probe",
            researcher_decision_log="E3 cannot be promoted without queue calibration and independent periods",
        )
    issues = registry.verify()
    print(
        json.dumps(
            {
                "registered": all_registered,
                "registry": args.registry,
                "issues": issues,
            },
            ensure_ascii=False,
        )
    )
    return 0 if all_registered and not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
