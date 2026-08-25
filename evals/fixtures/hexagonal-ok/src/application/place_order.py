from __future__ import annotations

from ..domain.order import Order
from ..domain.ports import IdGenerator, OrderRepository


class PlaceOrder:
    def __init__(self, repo: OrderRepository, ids: IdGenerator) -> None:
        self._repo = repo
        self._ids = ids

    def execute(self, customer_id: str, items: list[tuple[str, int, int]]) -> Order:
        order = Order(id=self._ids.next_id(), customer_id=customer_id)
        for sku, qty, unit_cents in items:
            order.add_line(sku, qty, unit_cents)
        order.place()
        self._repo.save(order)
        return order
