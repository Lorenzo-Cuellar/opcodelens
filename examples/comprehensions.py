"""Experiment: inlined comprehensions versus resumable generators."""

from collections.abc import Iterator


def build_values(limit: int) -> tuple[list[int], Iterator[int]]:
    """Create an eager list and a lazy generator from similar expressions."""

    squares = [value * value for value in range(limit) if value % 2 == 0]
    cubes = (value**3 for value in range(limit) if value % 2 == 1)
    return squares, cubes


eager, lazy = build_values(6)
materialized = list(lazy)
print(f"squares={eager}; odd cubes={materialized}")
