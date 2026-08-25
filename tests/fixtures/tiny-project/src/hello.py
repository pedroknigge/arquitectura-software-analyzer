"""Tiny app used only as a scanner fixture."""


def greet(name: str) -> str:
    if not name:
        return "hello"
    return f"hello {name}"


def add(left: int, right: int) -> int:
    return left + right


def total(values: list[int]) -> int:
    acc = 0
    for value in values:
        acc += value
    return acc


def main() -> None:
    print(greet("scanner"))
    print(add(2, 3))
    print(total([1, 2, 3, 4]))


if __name__ == "__main__":
    main()
