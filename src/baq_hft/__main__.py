"""CLI entry point for BAQ-HFT-LAB (P0)."""

from __future__ import annotations

import argparse

from baq_hft import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="baq-hft")
    parser.add_argument("--version", action="store_true")
    parser.add_argument("--status", action="store_true")
    args = parser.parse_args(argv)
    if args.version:
        print(f"baq-hft-lab {__version__}")
        return 0
    if args.status:
        print("P0: isolation, events, order book, features; no network, no orders")
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
