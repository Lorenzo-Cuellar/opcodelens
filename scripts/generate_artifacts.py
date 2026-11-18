"""Generate the text and DOT artifacts used to demonstrate OpcodeLens."""

from __future__ import annotations

import argparse
import contextlib
import io
from pathlib import Path

from opcodelens.cfg import build_cfg
from opcodelens.comparison import compare_execution
from opcodelens.discovery import analyze_file
from opcodelens.render.dot import render_cfg_dot, render_execution_cfg_dot
from opcodelens.render.terminal import (
    render_analysis,
    render_closures,
    render_comparison,
    render_trace,
)
from opcodelens.tracing import trace_analysis


ROOT = Path(__file__).parents[1]
EXAMPLES = ROOT / "examples"


def _analyze_and_trace(filename: str, *argv: str):
    analysis = analyze_file(EXAMPLES / filename)
    with contextlib.redirect_stdout(io.StringIO()):
        trace = trace_analysis(analysis, argv=tuple(argv))
    if trace.uncaught_exception:
        raise RuntimeError(f"{filename} failed: {trace.uncaught_exception}")
    return analysis, trace


def _by_name(analysis, name: str):
    return next(item for item in analysis.code_objects if item.metadata.name == name)


def generate(output_dir: Path) -> tuple[Path, ...]:
    """Generate a stable collection of demonstration reports and DOT files."""

    output_dir.mkdir(parents=True, exist_ok=True)
    artifacts: dict[str, str] = {}

    closure_analysis, closure_trace = _analyze_and_trace("closure_counter.py")
    artifacts["closure-analysis.txt"] = render_closures(closure_analysis) + "\n"
    artifacts["closure-execution.txt"] = render_comparison(
        compare_execution(closure_analysis, closure_trace)
    ) + "\n"

    control_analysis, control_trace = _analyze_and_trace("control_flow.py", "fast")
    classify = _by_name(control_analysis, "classify")
    control_graph = build_cfg(classify)
    control_comparison = compare_execution(control_analysis, control_trace)
    artifacts["control-flow.dot"] = render_cfg_dot(control_graph)
    artifacts["control-flow-execution.dot"] = render_execution_cfg_dot(
        control_graph, control_comparison
    )
    artifacts["control-flow-execution.txt"] = render_comparison(
        control_comparison, code_identifier=classify.identifier
    ) + "\n"

    recursion_analysis, recursion_trace = _analyze_and_trace("recursion.py")
    artifacts["recursion-trace.txt"] = render_trace(recursion_trace) + "\n"
    artifacts["recursion-comparison.txt"] = render_comparison(
        compare_execution(recursion_analysis, recursion_trace)
    ) + "\n"

    comprehension_analysis, comprehension_trace = _analyze_and_trace(
        "comprehensions.py"
    )
    artifacts["comprehensions-static.txt"] = render_analysis(comprehension_analysis) + "\n"
    artifacts["comprehensions-trace.txt"] = render_trace(comprehension_trace) + "\n"

    exception_analysis, exception_trace = _analyze_and_trace("exceptions.py")
    safe_divide = _by_name(exception_analysis, "safe_divide")
    exception_graph = build_cfg(safe_divide)
    exception_comparison = compare_execution(exception_analysis, exception_trace)
    artifacts["exceptions-cfg.dot"] = render_cfg_dot(exception_graph)
    artifacts["exceptions-execution.dot"] = render_execution_cfg_dot(
        exception_graph, exception_comparison
    )
    artifacts["exceptions-trace.txt"] = render_trace(exception_trace) + "\n"

    written: list[Path] = []
    for filename, contents in artifacts.items():
        destination = output_dir / filename
        destination.write_text(contents, encoding="utf-8")
        written.append(destination)
    manifest = output_dir / "MANIFEST.txt"
    manifest.write_text(
        "OpcodeLens generated artifacts\n" + "\n".join(sorted(artifacts)) + "\n",
        encoding="utf-8",
    )
    written.append(manifest)
    return tuple(written)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "generated",
        help="artifact destination (default: generated/)",
    )
    args = parser.parse_args()
    for path in generate(args.output_dir.resolve()):
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

