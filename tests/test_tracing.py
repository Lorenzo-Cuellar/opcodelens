"""Tests for opcode, call, return, and exception tracing."""

from __future__ import annotations

import sys
import unittest

from opcodelens.discovery import analyze_source
from opcodelens.tracing import trace_analysis


class TracingTests(unittest.TestCase):
    def test_counts_repeated_loop_opcodes(self) -> None:
        analysis = analyze_source("total = 0\nfor value in range(3):\n    total += value\n")
        result = trace_analysis(analysis)
        self.assertIsNone(result.uncaught_exception)
        self.assertTrue(any(count.count > 1 for count in result.opcode_counts))
        self.assertTrue(any(event.kind == "call" for event in result.events))
        self.assertTrue(any(event.kind == "return" for event in result.events))
        self.assertTrue(any(count.offset == 0 for count in result.opcode_counts))

    def test_traces_nested_calls_and_recursion(self) -> None:
        source = """
def factorial(value):
    if value <= 1:
        return 1
    return value * factorial(value - 1)
result = factorial(4)
"""
        analysis = analyze_source(source)
        function = next(item for item in analysis.code_objects if item.metadata.name == "factorial")
        result = trace_analysis(analysis)
        calls = [
            event
            for event in result.events
            if event.kind == "call" and event.code_identifier == function.identifier
        ]
        self.assertEqual(len(calls), 4)

    def test_records_handled_exception(self) -> None:
        source = "try:\n    1 / 0\nexcept ZeroDivisionError:\n    recovered = True\n"
        result = trace_analysis(analyze_source(source))
        self.assertIsNone(result.uncaught_exception)
        exceptions = [event for event in result.events if event.kind == "exception"]
        self.assertEqual(len(exceptions), 1)
        self.assertIn("ZeroDivisionError", exceptions[0].detail)

    def test_records_generator_yields_and_resumes(self) -> None:
        source = """
def values():
    yield 1
    yield 2
result = list(values())
"""
        analysis = analyze_source(source)
        generator = next(item for item in analysis.code_objects if item.metadata.name == "values")
        result = trace_analysis(analysis)
        generator_events = [
            event for event in result.events if event.code_identifier == generator.identifier
        ]
        self.assertEqual(sum(event.kind == "yield" for event in generator_events), 2)
        self.assertEqual(sum(event.kind == "resume" for event in generator_events), 2)
        self.assertTrue(any(event.kind == "return" for event in generator_events))

    def test_preserves_partial_trace_for_uncaught_exception(self) -> None:
        result = trace_analysis(analyze_source("raise ValueError('broken')\n"))
        self.assertEqual(result.uncaught_exception, "ValueError: broken")
        self.assertTrue(result.opcode_counts)
        self.assertTrue(any(event.kind == "exception" for event in result.events))

    def test_exposes_argv_and_restores_process_state(self) -> None:
        original_argv = sys.argv
        analysis = analyze_source("import sys\nobserved = sys.argv[1]\n")
        result = trace_analysis(analysis, argv=("example",))
        self.assertIsNone(result.uncaught_exception)
        self.assertIs(sys.argv, original_argv)


if __name__ == "__main__":
    unittest.main()
