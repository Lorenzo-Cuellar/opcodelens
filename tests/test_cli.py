"""Tests for the initial command-line boundary."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from opcodelens import __version__
from opcodelens.cli import build_parser, main
from opcodelens.runtime import require_cpython_313


class RuntimeTests(unittest.TestCase):
    def test_test_interpreter_is_supported(self) -> None:
        require_cpython_313()


class CliTests(unittest.TestCase):
    def test_version_command(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exit_code = main(["version"])
        self.assertEqual(exit_code, 0)
        self.assertIn(f"OpcodeLens {__version__}", output.getvalue())
        self.assertIn("CPython 3.13", output.getvalue())

    def test_command_is_required(self) -> None:
        parser = build_parser()
        with self.assertRaises(SystemExit):
            parser.parse_args([])

    def test_cfg_output_creates_parent_directory(self) -> None:
        fixture = Path(__file__).parent / "fixtures" / "nested.py"
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "nested" / "graph.dot"
            exit_code = main(
                ["cfg", str(fixture), "--format", "dot", "--output", str(output)]
            )
            self.assertEqual(exit_code, 0)
            self.assertIn("digraph cfg", output.read_text(encoding="utf-8"))

    def test_missing_source_is_a_concise_cli_error(self) -> None:
        error_output = io.StringIO()
        with contextlib.redirect_stderr(error_output), self.assertRaises(SystemExit):
            main(["inspect", "does-not-exist.py"])
        rendered = error_output.getvalue()
        self.assertIn("cannot read 'does-not-exist.py'", rendered)
        self.assertNotIn("Traceback", rendered)

    def test_syntax_error_is_a_concise_cli_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "invalid.py"
            source.write_text("if True print('broken')\n", encoding="utf-8")
            error_output = io.StringIO()
            with contextlib.redirect_stderr(error_output), self.assertRaises(SystemExit):
                main(["inspect", str(source)])
            rendered = error_output.getvalue()
            self.assertIn("cannot compile", rendered)
            self.assertIn("invalid syntax", rendered)
            self.assertNotIn("Traceback", rendered)


if __name__ == "__main__":
    unittest.main()
