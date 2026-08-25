from __future__ import annotations

from .adapters.http_api import handle_place
from .adapters.sql_order_repo import InMemoryOrderRepo
from .application.place_order import PlaceOrder
from .domain.ports import IdGenerator


class SeqIds(IdGenerator):
    def __init__(self) -> None:
        self._n = 0

    def next_id(self) -> str:
        self._n += 1
        return f"ord-{self._n}"


def build() -> PlaceOrder:
    return PlaceOrder(InMemoryOrderRepo(), SeqIds())


def place(body: dict) -> dict:
    return handle_place(build(), body)
