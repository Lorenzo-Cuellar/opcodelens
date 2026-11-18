"""Tests for the initial command-line boundary."""

from __future__ import annotations

import contextlib
import io
import unittest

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


if __name__ == "__main__":
    unittest.main()
