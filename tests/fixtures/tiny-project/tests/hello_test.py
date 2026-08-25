from src.hello import add, greet


def test_greet() -> None:
    assert greet("x") == "hello x"


def test_add() -> None:
    assert add(1, 2) == 3
