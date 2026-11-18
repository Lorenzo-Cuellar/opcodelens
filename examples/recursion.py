"""Experiment: repeated execution of one recursive code object."""


def factorial(value: int) -> int:
    """Compute a small factorial with an observable base-case branch."""

    if value <= 1:
        return 1
    return value * factorial(value - 1)


answer = factorial(5)
print(f"factorial(5)={answer}")

