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
    parser.add_argument("--tsmom", default="reports/tsmom_1d_v1.json")
    parser.add_argument("--carry", default="reports/carry_100u_365d.json")
    parser.add_argument("--liquidation-study", default="reports/liquidation_event_study_300s.json")
    parser.add_argument("--xsrev", default="reports/xsrev_7d_v1.json")
    parser.add_argument("--oi", default="reports/oi_flow_29d.json")
    parser.add_argument("--rpi", default="reports/rpi_compare_60s.json")
    parser.add_argument("--rpi300", default="reports/rpi_compare_300s.json")
    parser.add_argument("--rpi-oos", default="reports/rpi_oos_300s.json")
    parser.add_argument("--liq-verdict", default="docs/LIQ_CASCADE_V1_VERDICT.md")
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
    tsmom = ExperimentSpec(
        experiment_id="TSMOM-1D-V1",
        version="1.0.1",
        hypothesis="fixed 20-day long-only time-series momentum persists out of sample",
        feature_spec="20 daily closes; next-open entry",
        label_spec="one-day open-to-open return after 10bps round-trip cost",
        data_version="BTC/ETH/SOL daily perp klines, 6 years",
        split_spec="2021-2023 train; 2024-2025 validation; 2026 holdout",
        cost_model="5bps fee per side",
        execution_model="1x daily next-open, 50U notional / 100U capital",
        kill_criteria="holdout net<=0, PF<1.2, or DD>5U",
        status="FIXED_PREREGISTRATION",
    )
    carry = ExperimentSpec(
        experiment_id="CARRY-100U-V1",
        version="1.0.1",
        hypothesis="100U delta-neutral funding/basis carry is economically useful",
        feature_spec="spot/perp 8h closes and funding events",
        label_spec="carry return with 4 fee sides",
        data_version="BTC/ETH/SOL 30/90/365d public data",
        split_spec="fixed windows; no parameter search",
        cost_model="5bps per side, 4 sides",
        execution_model="long spot + short perp, 50U notional",
        kill_criteria="not attractive after basis/fees/risk",
        status="OBSERVATION_ONLY",
    )
    liquidation = ExperimentSpec(
        experiment_id="LIQ-CASCADE-V1",
        version="1.0.1",
        hypothesis="concentrated liquidations predict 1m/5m/15m state changes",
        feature_spec="1s liquidation notional/imbalance/symbol breadth",
        label_spec="post-event close-to-close returns",
        data_version="public !forceOrder@arr forward capture",
        split_spec="non-overlapping confirmation sample required",
        cost_model="20bps research reference; no fills",
        execution_model="OBSERVATION_ONLY",
        kill_criteria="unstable sign, CI includes zero, or insufficient independent events",
        status="EXPLORATORY_DERIVED",
    )
    xsrev = ExperimentSpec(
        experiment_id="XSREV-7D-V1",
        version="1.0.1",
        hypothesis="fixed 6-coin 7-day cross-sectional reversal persists",
        feature_spec="7-day returns over fixed universe",
        label_spec="next-week open-to-open long worst / short best",
        data_version="BTC/ETH/BNB/SOL/XRP/DOGE daily perp klines",
        split_spec="2021-2023 train; 2024-2025 validation; 2026 holdout",
        cost_model="5bps per side, two legs",
        execution_model="50U per leg, weekly rebalance",
        kill_criteria="holdout<=0, PF<1.2, DD>5U, or ruin",
        status="FIXED_PREREGISTRATION",
    )
    oi = ExperimentSpec(
        experiment_id="OI-FLOW-29D-V1",
        version="1.0.1",
        hypothesis="OI change and taker flow predict 1h/4h returns",
        feature_spec="1h OI change and taker buy/sell ratio",
        label_spec="future 1h/4h close-to-close bps",
        data_version="29 days public 5m OI/taker + 1h klines",
        split_spec="single 29-day window; 12-test family threshold",
        cost_model="not applied; signal screen only",
        execution_model="OBSERVATION_ONLY",
        kill_criteria="all max IC below family-wise threshold",
        status="OBSERVATION_ONLY",
    )
    rpi = ExperimentSpec(
        experiment_id="RPI-DUAL-BOOK-V1",
        version="1.0.1",
        hypothesis="RPI book materially changes top-of-book liquidity or OBI",
        feature_spec="synchronized normal and RPI top5 books",
        label_spec="mid/spread/depth/OBI differences",
        data_version="BTCUSDT 60s synchronized public capture",
        split_spec="single path; no OOS",
        cost_model="not applied",
        execution_model="OBSERVATION_ONLY",
        kill_criteria="no stable RPI effect across time/events",
        status="OBSERVATION_ONLY",
    )
    rpi300 = ExperimentSpec(
        experiment_id="RPI-DUAL-BOOK-300S-V1",
        version="1.0.1",
        hypothesis="RPI effect persists over a 300s synchronized sample",
        feature_spec="normal/RPI top5 books with event-age alignment",
        label_spec="mid/spread/depth/OBI differences",
        data_version="BTCUSDT 300s synchronized public capture",
        split_spec="single path; no OOS",
        cost_model="not applied",
        execution_model="OBSERVATION_ONLY",
        kill_criteria="no stable RPI effect after age adjustment",
        status="OBSERVATION_ONLY",
    )
    all_registered = True
    for spec in (
        taker,
        maker,
        paper,
        latency_sim,
        paper_60s,
        tsmom,
        carry,
        liquidation,
        xsrev,
        oi,
        rpi,
        rpi300,
    ):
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
    if (
        Path(args.tsmom).exists()
        and ("TSMOM-1D-V1", "REJECTED") not in existing
    ):
        registry.record_result(
            "TSMOM-1D-V1",
            result="REJECTED",
            artifact_hash=digest(Path(args.tsmom)),
            attempt_count=1,
            failure_reason="holdout all negative; PF<1.2; DD>5U",
            researcher_decision_log="Do not tune lookback after seeing holdout",
        )
    if (
        Path(args.carry).exists()
        and ("CARRY-100U-V1", "NOT_ATTRACTIVE") not in existing
    ):
        registry.record_result(
            "CARRY-100U-V1",
            result="NOT_ATTRACTIVE",
            artifact_hash=digest(Path(args.carry)),
            attempt_count=1,
            failure_reason="small annualized carry; SOL negative; risk not compensated",
            researcher_decision_log="No live or paper promotion at 100U",
        )
    if (
        Path(args.liquidation_study).exists()
        and ("LIQ-CASCADE-V1", "EXPLORATORY") not in existing
    ):
        registry.record_result(
            "LIQ-CASCADE-V1",
            result="EXPLORATORY",
            artifact_hash=digest(Path(args.liquidation_study)),
            attempt_count=1,
            failure_reason="overlapping windows and post-selection bias",
            researcher_decision_log="Collect non-overlapping multi-hour samples before promotion",
        )
    if (
        Path(args.xsrev).exists()
        and ("XSREV-7D-V1", "REJECTED_RUINED") not in existing
    ):
        registry.record_result(
            "XSREV-7D-V1",
            result="REJECTED_RUINED",
            artifact_hash=digest(Path(args.xsrev)),
            attempt_count=1,
            failure_reason="full-period ruin; holdout negative; PF<1.2",
            researcher_decision_log="Do not tune universe or hold period",
        )
    if (
        Path(args.oi).exists()
        and ("OI-FLOW-29D-V1", "NO_SIGNAL") not in existing
    ):
        registry.record_result(
            "OI-FLOW-29D-V1",
            result="NO_SIGNAL",
            artifact_hash=digest(Path(args.oi)),
            attempt_count=12,
            failure_reason="all max abs IC below family-wise threshold",
            researcher_decision_log="Do not use OI/taker as a filter from this window",
        )
    if (
        Path(args.rpi).exists()
        and ("RPI-DUAL-BOOK-V1", "INCONCLUSIVE") not in existing
    ):
        registry.record_result(
            "RPI-DUAL-BOOK-V1",
            result="INCONCLUSIVE",
            artifact_hash=digest(Path(args.rpi)),
            attempt_count=1,
            failure_reason="60s only; RPI 500ms vs normal 100ms; no stable OOS effect",
            researcher_decision_log="Keep separate; require multi-hour synchronized capture",
        )
    if (
        Path(args.rpi300).exists()
        and ("RPI-DUAL-BOOK-300S-V1", "INCONCLUSIVE") not in existing
    ):
        registry.record_result(
            "RPI-DUAL-BOOK-300S-V1",
            result="INCONCLUSIVE",
            artifact_hash=digest(Path(args.rpi300)),
            attempt_count=1,
            failure_reason="mid median 0; mean -0.021bps; RPI age median 250ms",
            researcher_decision_log="Keep observation-only; no strategy promotion",
        )
    if (
        Path(args.rpi_oos).exists()
        and ("RPI-DUAL-BOOK-300S-V1", "NOT_CONFIRMED") not in existing
    ):
        registry.record_result(
            "RPI-DUAL-BOOK-300S-V1",
            result="NOT_CONFIRMED",
            artifact_hash=digest(Path(args.rpi_oos)),
            attempt_count=2,
            failure_reason="second 300s sample did not reproduce mid/OBI ICs",
            researcher_decision_log="Close RPI direction; do not tune",
        )
    if (
        Path(args.liq_verdict).exists()
        and ("LIQ-CASCADE-V1", "NO-GO") not in existing
    ):
        registry.record_result(
            "LIQ-CASCADE-V1",
            result="NO-GO",
            artifact_hash=digest(Path(args.liq_verdict)),
            attempt_count=6,
            failure_reason="cost-adjusted horizons non-positive; Kline 418 left alignment incomplete",
            researcher_decision_log="Close liquidation branch; do not tune thresholds",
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
