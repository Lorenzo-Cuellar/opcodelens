"""Tests for the reproducible demonstration artifact workflow."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from scripts.generate_artifacts import generate


class ArtifactGenerationTests(unittest.TestCase):
    def test_generates_expected_text_and_dot_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            written = generate(output)
            names = {path.name for path in written}
            self.assertIn("control-flow-execution.dot", names)
            self.assertIn("exceptions-trace.txt", names)
            self.assertIn("MANIFEST.txt", names)
            dot = (output / "control-flow-execution.dot").read_text(encoding="utf-8")
            self.assertIn("digraph cfg_execution", dot)
            self.assertIn("count=", dot)
            manifest = (output / "MANIFEST.txt").read_text(encoding="utf-8")
            self.assertIn("recursion-comparison.txt", manifest)


if __name__ == "__main__":
    unittest.main()

