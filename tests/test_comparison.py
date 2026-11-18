"""Tests for static-versus-dynamic instruction comparison."""

from __future__ import annotations

import unittest

from opcodelens.cfg import build_cfg
from opcodelens.comparison import compare_execution, instructions_for_code
from opcodelens.discovery import analyze_source
from opcodelens.render.dot import render_execution_cfg_dot
from opcodelens.render.terminal import render_comparison
from opcodelens.tracing import trace_analysis


def compare(source: str):
    analysis = analyze_source(source)
    return compare_execution(analysis, trace_analysis(analysis))


class ComparisonTests(unittest.TestCase):
    def test_classifies_unreached_once_and_repeated(self) -> None:
        result = compare(
            "flag = True\nif flag:\n    selected = 1\nelse:\n    selected = 2\n"
            "for item in range(3):\n    selected += item\n"
        )
        statuses = {item.status for item in result.instructions}
        self.assertEqual(statuses, {"unreached", "once", "repeated"})

    def test_uncalled_function_is_entirely_unreached(self) -> None:
        result = compare("def unused():\n    return 42\n")
        function = next(
            item for item in result.analysis.code_objects if item.metadata.name == "unused"
        )
        instructions = instructions_for_code(result, function.identifier)
        self.assertTrue(instructions)
        self.assertTrue(all(item.status == "unreached" for item in instructions))

    def test_terminal_report_contains_summary_and_counts(self) -> None:
        report = render_comparison(compare("value = 1\n"))
        self.assertIn("Static versus dynamic execution", report)
        self.assertIn("Summary:", report)
        self.assertIn("once", report)

    def test_execution_dot_contains_heat_legend_and_counts(self) -> None:
        result = compare("for item in range(2):\n    value = item\n")
        graph = build_cfg(result.analysis.code_objects[0])
        dot = render_execution_cfg_dot(graph, result)
        self.assertIn("cfg_execution", dot)
        self.assertIn("unreached | green: once | orange: repeated", dot)
        self.assertIn("repeated", dot)
        self.assertIn("fillcolor", dot)
        self.assertIn("count=", dot)
        self.assertNotIn("[0x ", dot)


if __name__ == "__main__":
    unittest.main()
