"""Tests for CPython 3.13 control-flow graph construction."""

from __future__ import annotations

import unittest

from opcodelens.cfg import build_cfg
from opcodelens.discovery import analyze_source
from opcodelens.render.dot import render_cfg_dot


def module_cfg(source: str):
    return build_cfg(analyze_source(source).code_objects[0])


class ControlFlowTests(unittest.TestCase):
    def test_branch_has_taken_and_fallthrough_edges(self) -> None:
        graph = module_cfg("value = 1\nif value:\n    result = 2\nelse:\n    result = 3\n")
        kinds = {edge.kind for edge in graph.edges}
        self.assertIn("conditional", kinds)
        self.assertIn("fallthrough", kinds)
        self.assertTrue(all(block.instructions for block in graph.blocks))

    def test_loop_has_back_edge(self) -> None:
        graph = module_cfg("for value in range(3):\n    print(value)\n")
        back_edges = [edge for edge in graph.edges if edge.is_back_edge]
        self.assertTrue(back_edges)
        self.assertTrue(any(edge.target == "B24" or edge.kind == "jump" for edge in back_edges))

    def test_return_has_explicit_exit_edge(self) -> None:
        analysis = analyze_source("def choose(value):\n    if value:\n        return 1\n    return 2\n")
        function = next(item for item in analysis.code_objects if item.metadata.name == "choose")
        graph = build_cfg(function)
        returns = [edge for edge in graph.edges if edge.kind == "return"]
        self.assertEqual(len(returns), 2)
        self.assertTrue(all(edge.target is None for edge in returns))

    def test_exception_table_adds_handler_edges(self) -> None:
        graph = module_cfg("try:\n    1 / 0\nexcept ZeroDivisionError:\n    result = 1\n")
        exception_edges = [edge for edge in graph.edges if edge.kind == "exception"]
        self.assertTrue(exception_edges)
        self.assertTrue(all(edge.target is not None for edge in exception_edges))

    def test_dot_marks_exception_and_loop_edges(self) -> None:
        exception_dot = render_cfg_dot(module_cfg("try:\n    1 / 0\nexcept:\n    pass\n"))
        loop_dot = render_cfg_dot(module_cfg("for item in range(2):\n    pass\n"))
        self.assertIn("digraph cfg", exception_dot)
        self.assertIn("color=red", exception_dot)
        self.assertIn("color=blue", loop_dot)

    def test_dot_normalizes_code_object_constants(self) -> None:
        analysis = analyze_source("def nested():\n    return 1\n")
        dot = render_cfg_dot(build_cfg(analysis.code_objects[0]))
        self.assertIn("<code object nested at line 1>", dot)
        self.assertNotIn("0x", dot)


if __name__ == "__main__":
    unittest.main()
