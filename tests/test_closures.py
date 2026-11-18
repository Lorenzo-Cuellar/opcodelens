"""Tests for lexical closure relationship analysis."""

from __future__ import annotations

import unittest
from pathlib import Path

from opcodelens.closures import analyze_closures
from opcodelens.discovery import analyze_file, analyze_source


FIXTURE = Path(__file__).parent / "fixtures" / "nested.py"


class ClosureTests(unittest.TestCase):
    def test_connects_captures_to_cell_provider(self) -> None:
        captures = analyze_closures(analyze_file(FIXTURE))
        total_captures = [item for item in captures if item.variable == "total"]
        self.assertEqual(len(total_captures), 2)
        self.assertTrue(all(item.provider_kind == "cell" for item in total_captures))
        self.assertTrue(all(item.provider_identifier.endswith(":outer@4") for item in total_captures))

    def test_distinguishes_mutation_from_read(self) -> None:
        captures = analyze_closures(analyze_file(FIXTURE))
        by_consumer = {item.consumer_identifier: item for item in captures if item.variable == "total"}
        increment = next(item for key, item in by_consumer.items() if "increment" in key)
        lambda_capture = next(item for key, item in by_consumer.items() if "<lambda>" in key)
        self.assertIn("STORE_DEREF", increment.access_opnames)
        self.assertNotIn("STORE_DEREF", lambda_capture.access_opnames)

    def test_tracks_forwarded_free_variable(self) -> None:
        source = """
def outer():
    value = 1
    def middle():
        def inner():
            return value
        return inner
    return middle
"""
        captures = analyze_closures(analyze_source(source))
        by_name = {
            next(obj.metadata.name for obj in analyze_source(source).code_objects if obj.identifier == item.consumer_identifier): item
            for item in captures
        }
        self.assertEqual(by_name["middle"].provider_kind, "cell")
        self.assertEqual(by_name["inner"].provider_kind, "forwarded-free")


if __name__ == "__main__":
    unittest.main()
