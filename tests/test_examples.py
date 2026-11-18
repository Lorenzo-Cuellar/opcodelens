"""Integration tests that protect the claims made by the demonstrations."""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

from opcodelens.cfg import build_cfg
from opcodelens.closures import analyze_closures
from opcodelens.comparison import compare_execution, instructions_for_code
from opcodelens.discovery import analyze_file
from opcodelens.tracing import trace_analysis


EXAMPLES = Path(__file__).parents[1] / "examples"


def run_example(name: str, *args: str):
    analysis = analyze_file(EXAMPLES / name)
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        trace = trace_analysis(analysis, argv=tuple(args))
    return analysis, trace, output.getvalue()


class ExampleIntegrationTests(unittest.TestCase):
    def test_all_examples_run_without_uncaught_exceptions(self) -> None:
        expected_output = {
            "closure_counter.py": "history=[11, 16]",
            "control_flow.py": "fast: direct total=10",
            "recursion.py": "factorial(5)=120",
            "comprehensions.py": "odd cubes=[1, 27, 125]",
            "exceptions.py": "recovered=None",
        }
        for filename, expected in expected_output.items():
            with self.subTest(filename=filename):
                _analysis, trace, output = run_example(filename)
                self.assertIsNone(trace.uncaught_exception)
                self.assertIn(expected, output)

    def test_closure_example_shows_rebinding_and_mutable_capture(self) -> None:
        analysis = analyze_file(EXAMPLES / "closure_counter.py")
        captures = analyze_closures(analysis)
        increment = next(
            item for item in analysis.code_objects if item.metadata.name == "increment"
        )
        names = {
            item.variable
            for item in captures
            if item.consumer_identifier == increment.identifier
        }
        self.assertEqual(names, {"history", "total"})
        opnames = {item.opname for item in increment.instructions}
        self.assertIn("STORE_DEREF", opnames)
        self.assertIn("LOAD_DEREF", opnames)

    def test_control_flow_runs_different_static_regions(self) -> None:
        fast_analysis, fast_trace, _output = run_example("control_flow.py", "fast")
        slow_analysis, slow_trace, _output = run_example("control_flow.py", "slow")
        fast = compare_execution(fast_analysis, fast_trace)
        slow = compare_execution(slow_analysis, slow_trace)
        fast_function = next(
            item for item in fast_analysis.code_objects if item.metadata.name == "classify"
        )
        fast_counts = {
            item.instruction.offset: item.count
            for item in instructions_for_code(fast, fast_function.identifier)
        }
        slow_counts = {
            item.instruction.offset: item.count
            for item in instructions_for_code(slow, fast_function.identifier)
        }
        self.assertNotEqual(fast_counts, slow_counts)
        self.assertIn("conditional", {edge.kind for edge in build_cfg(fast_function).edges})
        self.assertTrue(any(edge.is_back_edge for edge in build_cfg(fast_function).edges))

    def test_recursion_reuses_function_code_object(self) -> None:
        analysis, trace, _output = run_example("recursion.py")
        factorial = next(
            item for item in analysis.code_objects if item.metadata.name == "factorial"
        )
        calls = [
            event
            for event in trace.events
            if event.kind == "call" and event.code_identifier == factorial.identifier
        ]
        self.assertEqual(len(calls), 5)

    def test_comprehension_and_generator_have_different_structure(self) -> None:
        analysis = analyze_file(EXAMPLES / "comprehensions.py")
        names = [item.metadata.name for item in analysis.code_objects]
        self.assertNotIn("<listcomp>", names)
        self.assertIn("<genexpr>", names)
        builder = next(
            item for item in analysis.code_objects if item.metadata.name == "build_values"
        )
        self.assertIn("LIST_APPEND", {item.opname for item in builder.instructions})

    def test_exception_example_has_static_and_dynamic_exception_evidence(self) -> None:
        analysis, trace, _output = run_example("exceptions.py")
        function = next(
            item for item in analysis.code_objects if item.metadata.name == "safe_divide"
        )
        self.assertTrue(function.exception_entries)
        self.assertIn("exception", {edge.kind for edge in build_cfg(function).edges})
        self.assertTrue(
            any(
                event.kind == "exception" and "ZeroDivisionError" in event.detail
                for event in trace.events
            )
        )


if __name__ == "__main__":
    unittest.main()
