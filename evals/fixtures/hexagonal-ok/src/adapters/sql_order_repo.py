from __future__ import annotations

from ..domain.order import Line, Order
from ..domain.ports import OrderRepository


class InMemoryOrderRepo(OrderRepository):
    """Stand-in adapter. A SQL implementation would live here too."""

    def __init__(self) -> None:
        self._rows: dict[str, Order] = {}

    def get(self, order_id: str) -> Order:
        return self._rows[order_id]

    def save(self, order: Order) -> None:
        self._rows[order.id] = Order(
            id=order.id,
            customer_id=order.customer_id,
            lines=[Line(line.sku, line.qty, line.unit_cents) for line in order.lines],
            status=order.status,
        )
