"""Experiment: rebinding and mutation through shared closure cells."""


def make_counter(start: int = 0):
    """Return a counter closure and its shared history list."""

    total = start
    history: list[int] = []

    def increment(step: int = 1) -> int:
        nonlocal total
        total += step
        history.append(total)
        return total

    return increment, history


counter, observed_history = make_counter(10)
first = counter()
second = counter(5)
print(f"counter values: {first}, {second}; history={observed_history}")

