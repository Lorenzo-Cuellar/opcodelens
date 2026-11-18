"""Command-line interface for OpcodeLens."""

from __future__ import annotations

import argparse
from collections.abc import Sequence
from pathlib import Path

from ._version import __version__
from .discovery import analyze_file
from .cfg import build_cfgs
from .comparison import compare_execution
from .render.dot import render_cfg_dot, render_execution_cfg_dot
from .render.terminal import render_analysis, render_cfg, render_closures
from .render.terminal import render_trace
from .render.terminal import render_comparison
from .tracing import trace_analysis
from .runtime import UnsupportedRuntimeError, require_cpython_313, runtime_description


def _analyze(parser: argparse.ArgumentParser, source: str):
    """Analyze a source path or report a concise command-line error."""

    try:
        return analyze_file(source)
    except SyntaxError as error:
        location = f"{error.filename or source}:{error.lineno or '?'}:{error.offset or '?'}"
        parser.error(f"cannot compile {location}: {error.msg}")
    except (OSError, UnicodeError) as error:
        parser.error(f"cannot read {source!r}: {error}")


def _emit(rendered: str, output: Path | None) -> None:
    """Write a report to a file or standard output."""

    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="" if rendered.endswith("\n") else "\n")


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser without performing any analysis."""

    parser = argparse.ArgumentParser(
        prog="opcodelens",
        description="Explore CPython 3.13 bytecode structure and execution.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("version", help="show OpcodeLens and interpreter versions")
    inspect_parser = subparsers.add_parser(
        "inspect", help="recursively display code objects and instructions"
    )
    inspect_parser.add_argument("source", help="Python source file to inspect")
    closures_parser = subparsers.add_parser(
        "closures", help="show captured variables and closure bytecodes"
    )
    closures_parser.add_argument("source", help="Python source file to inspect")
    cfg_parser = subparsers.add_parser("cfg", help="build control-flow graphs")
    cfg_parser.add_argument("source", help="Python source file to inspect")
    cfg_parser.add_argument("--code", help="code-object identifier (default: module)", default="module")
    cfg_parser.add_argument("--format", choices=("terminal", "dot"), default="terminal")
    cfg_parser.add_argument("--output", type=Path, help="write output to this file")
    trace_parser = subparsers.add_parser("trace", help="execute with opcode-level tracing")
    trace_parser.add_argument("source", help="Python source file to execute")
    trace_parser.add_argument(
        "program_args",
        nargs="*",
        help="arguments exposed through sys.argv (use -- before option-like values)",
    )
    trace_parser.add_argument(
        "--events", action="store_true", help="include every opcode event, not only aggregate counts"
    )
    compare_parser = subparsers.add_parser(
        "compare", help="compare static instructions with one observed run"
    )
    compare_parser.add_argument("source", help="Python source file to execute")
    compare_parser.add_argument("--code", help="code-object identifier (default: all for terminal)")
    compare_parser.add_argument("--format", choices=("terminal", "dot"), default="terminal")
    compare_parser.add_argument("--output", type=Path, help="write output to this file")
    compare_parser.add_argument(
        "program_args",
        nargs="*",
        help="arguments exposed through sys.argv (use -- before option-like values)",
    )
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

    if args.command == "inspect":
        print(render_analysis(_analyze(parser, args.source)))
        return 0

    if args.command == "closures":
        print(render_closures(_analyze(parser, args.source)))
        return 0

    if args.command == "cfg":
        analysis = _analyze(parser, args.source)
        graphs = {
            graph.code_identifier: graph for graph in build_cfgs(analysis.code_objects)
        }
        if args.code not in graphs:
            parser.error(f"unknown code object {args.code!r}; use 'inspect' to list identifiers")
        rendered = render_cfg_dot(graphs[args.code]) if args.format == "dot" else render_cfg(graphs[args.code])
        _emit(rendered, args.output)
        return 0

    if args.command == "trace":
        analysis = _analyze(parser, args.source)
        result = trace_analysis(analysis, argv=tuple(args.program_args))
        print(render_trace(result, include_opcodes=args.events))
        return 1 if result.uncaught_exception else 0

    if args.command == "compare":
        analysis = _analyze(parser, args.source)
        trace = trace_analysis(analysis, argv=tuple(args.program_args))
        comparison = compare_execution(analysis, trace)
        if args.format == "dot":
            identifier = args.code or "module"
            graphs = {graph.code_identifier: graph for graph in build_cfgs(analysis.code_objects)}
            if identifier not in graphs:
                parser.error(f"unknown code object {identifier!r}; use 'inspect' to list identifiers")
            rendered = render_execution_cfg_dot(graphs[identifier], comparison)
        else:
            try:
                rendered = render_comparison(comparison, code_identifier=args.code)
            except ValueError as error:
                parser.error(str(error))
        _emit(rendered, args.output)
        return 1 if trace.uncaught_exception else 0

    parser.error(f"unknown command: {args.command}")


if __name__ == "__main__":
    raise SystemExit(main())
