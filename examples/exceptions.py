"""Experiment: static handlers and observed exception execution."""


def safe_divide(numerator: int, denominator: int) -> float | None:
    """Catch a selected arithmetic failure while always running cleanup."""

    try:
        result = numerator / denominator
    except ZeroDivisionError:
        result = None
    finally:
        completed = True
    assert completed
    return result


successful = safe_divide(8, 2)
recovered = safe_divide(8, 0)
print(f"successful={successful}; recovered={recovered}")

