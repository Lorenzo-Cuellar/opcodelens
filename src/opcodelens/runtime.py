"""Runtime compatibility checks for OpcodeLens."""

from __future__ import annotations

import platform
import sys


class UnsupportedRuntimeError(RuntimeError):
    """Raised when OpcodeLens is run outside its supported interpreter."""


def runtime_description() -> str:
    """Return a compact description of the active Python implementation."""

    version = ".".join(str(part) for part in sys.version_info[:3])
    return f"{platform.python_implementation()} {version}"


def require_cpython_313() -> None:
    """Require CPython 3.13, whose bytecode contract this project studies."""

    if platform.python_implementation() != "CPython" or sys.version_info[:2] != (3, 13):
        raise UnsupportedRuntimeError(
            "OpcodeLens requires CPython 3.13; "
            f"the active runtime is {runtime_description()}."
        )

