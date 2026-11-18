"""Tests for recursive static bytecode discovery."""

from __future__ import annotations

import dis
import unittest
from pathlib import Path

from opcodelens.discovery import analyze_file, analyze_source


FIXTURE = Path(__file__).parent / "fixtures" / "nested.py"


class DiscoveryTests(unittest.TestCase):
    def test_discovers_all_nested_code_objects(self) -> None:
        analysis = analyze_file(FIXTURE)
        names = [item.metadata.name for item in analysis.code_objects]
        # CPython 3.13 inlines list comprehensions, but generator expressions
        # retain their own resumable code objects.
        self.assertEqual(names, ["<module>", "outer", "increment", "<genexpr>", "<lambda>"])
        self.assertEqual(analysis.code_objects[0].identifier, "module")
        self.assertEqual(analysis.code_objects[1].parent_identifier, "module")

    def test_list_comprehension_is_inlined_in_cpython_313(self) -> None:
        analysis = analyze_file(FIXTURE)
        names = [item.metadata.name for item in analysis.code_objects]
        self.assertNotIn("<listcomp>", names)
        outer = next(item for item in analysis.code_objects if item.metadata.name == "outer")
        self.assertIn("LIST_APPEND", {item.opname for item in outer.instructions})

    def test_records_closure_metadata_and_instructions(self) -> None:
        analysis = analyze_file(FIXTURE)
        by_name = {item.metadata.name: item for item in analysis.code_objects}
        self.assertEqual(by_name["outer"].metadata.cell_variables, ("total",))
        self.assertEqual(by_name["increment"].metadata.free_variables, ("total",))
        self.assertIn("STORE_DEREF", {item.opname for item in by_name["increment"].instructions})
        self.assertTrue(all(isinstance(item.stack_effect, int) for item in by_name["outer"].instructions))

    def test_records_jump_targets_and_source_positions(self) -> None:
        analysis = analyze_source("for item in range(2):\n    print(item)\n", "loop.py")
        module = analysis.code_objects[0]
        jumps = [item for item in module.instructions if item.opcode in dis.hasjump]
        self.assertTrue(jumps)
        self.assertTrue(all(item.jump_target is not None for item in jumps))
        self.assertTrue(any(item.position.line == 1 for item in module.instructions))

    def test_decodes_exception_table(self) -> None:
        analysis = analyze_source("try:\n    1 / 0\nexcept ZeroDivisionError:\n    pass\n")
        entries = analysis.code_objects[0].exception_entries
        self.assertGreaterEqual(len(entries), 1)
        self.assertTrue(all(entry.start < entry.end for entry in entries))


if __name__ == "__main__":
    unittest.main()
