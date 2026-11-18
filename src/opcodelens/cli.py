"""Command-line interface for OpcodeLens."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from ._version import __version__
from .runtime import UnsupportedRuntimeError, require_cpython_313, runtime_description


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser without performing any analysis."""

    parser = argparse.ArgumentParser(
        prog="opcodelens",
        description="Explore CPython 3.13 bytecode structure and execution.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("version", help="show OpcodeLens and interpreter versions")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the OpcodeLens command-line interface."""

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        require_cpython_313()
    except UnsupportedRuntimeError as error:
        parser.error(str(error))

    if args.command == "version":
        print(f"OpcodeLens {__version__} ({runtime_description()})")
        return 0

    parser.error(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())

