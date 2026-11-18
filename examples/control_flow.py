"""Experiment: compare one selected branch with static alternatives."""

from __future__ import annotations

import sys


def classify(values: list[int], mode: str) -> tuple[str, int]:
    """Use a branch and loop whose dynamic path depends on *mode*."""

    total = 0
    if mode == "fast":
        label = "direct"
        for value in values:
            total += value
    else:
        label = "weighted"
        for index, value in enumerate(values, start=1):
            total += index * value
    return label, total


selected_mode = sys.argv[1] if len(sys.argv) > 1 else "fast"
label, result = classify([2, 3, 5], selected_mode)
print(f"{selected_mode}: {label} total={result}")

