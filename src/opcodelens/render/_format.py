"""Small formatting helpers shared by renderers."""

from __future__ import annotations


def names(values: tuple[str, ...]) -> str:
    """Format a tuple of names compactly."""

    return ", ".join(values) if values else "-"

