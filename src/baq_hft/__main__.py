"""CLI entry point for BAQ-HFT-LAB."""

from __future__ import annotations

import argparse
import importlib
import sys

from baq_hft import __version__

COMMANDS = {
    "capture": "baq_hft.run_capture_book",
    "capture-rpi": "baq_hft.run_capture_rpi",
    "quality": "baq_hft.run_quality_gate",
    "fault-injection": "baq_hft.run_g0_fault_injection",
    "replay": "baq_hft.run_replay",
    "paper": "baq_hft.run_forward_paper",
    "stress": "baq_hft.run_stress",
    "sim": "baq_hft.run_sim",
    "maker": "baq_hft.run_maker_study",
    "parity": "baq_hft.run_parity",
    "recover-store": "baq_hft.run_recover_store",
    "capture-stats": "baq_hft.run_capture_stats",
    "leverage": "baq_hft.run_leverage_analysis",
    "leverage-sweep": "baq_hft.run_leverage_sweep",
    "capture-liquidations": "baq_hft.run_capture_liquidations",
    "liquidation-paper": "baq_hft.run_liquidation_paper",
    "liquidation-quality": "baq_hft.run_liquidation_quality",
    "liquidation-study": "baq_hft.run_liquidation_event_study",
    "carry-study": "baq_hft.run_carry_study",
    "momentum-study": "baq_hft.run_momentum_study",
    "xsrev-study": "baq_hft.run_xsrev_study",
    "oi-study": "baq_hft.run_oi_study",
    "capture-dual-book": "baq_hft.run_capture_dual_book",
    "rpi-compare": "baq_hft.run_rpi_compare",
    "rpi-oos": "baq_hft.run_rpi_oos",
    "liq-multisession": "baq_hft.run_liq_multisession",
    "rebuild-liquidations": "baq_hft.run_rebuild_liquidations",
    "benchmark": "baq_hft.run_benchmark",
    "exchange-info": "baq_hft.run_exchange_info",
    "cost-precheck": "baq_hft.run_cost_precheck",
}


def _run_module(module_name: str, argv: list[str]) -> int:
    module = importlib.import_module(module_name)
    return int(module.main(argv))


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] in COMMANDS:
        return _run_module(COMMANDS[raw[0]], raw[1:])
    parser = argparse.ArgumentParser(prog="baq-hft")
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--status", action="store_true")
    subparsers = parser.add_subparsers(dest="command")
    subparsers.add_parser("status")
    for name in COMMANDS:
        command = subparsers.add_parser(name)
        command.add_argument("args", nargs=argparse.REMAINDER)
    args = parser.parse_args(raw)
    if args.version:
        print(f"baq-hft-lab {__version__}")
        return 0
    if args.status or args.command == "status":
        print(
            "P0-P8 research harness ready; public data only; "
            "Taker 5-60s NO-GO; Paper is NO_TRADE; no account/key/order"
        )
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
