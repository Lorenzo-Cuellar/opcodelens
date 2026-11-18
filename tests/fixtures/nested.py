"""Small fixture containing several nested code-object forms."""


def outer(start: int):
    total = start

    def increment(step: int = 1) -> int:
        nonlocal total
        total += step
        return total

    squares = [value * value for value in range(3)]
    countdown = (value for value in range(2, -1, -1))
    transform = lambda value: value + total
    return increment, squares, countdown, transform
