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
