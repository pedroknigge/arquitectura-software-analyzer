from __future__ import annotations

from dataclasses import dataclass, field


class OrderError(ValueError):
    pass


@dataclass
class Line:
    sku: str
    qty: int
    unit_cents: int

    def total(self) -> int:
        return self.qty * self.unit_cents


@dataclass
class Order:
    id: str
    customer_id: str
    lines: list[Line] = field(default_factory=list)
    status: str = "draft"

    def add_line(self, sku: str, qty: int, unit_cents: int) -> None:
        if self.status != "draft":
            raise OrderError("cannot mutate a placed order")
        if qty <= 0 or unit_cents < 0:
            raise OrderError("invalid line")
        self.lines.append(Line(sku=sku, qty=qty, unit_cents=unit_cents))

    def subtotal(self) -> int:
        return sum(line.total() for line in self.lines)

    def place(self) -> None:
        if not self.lines:
            raise OrderError("empty order")
        self.status = "placed"
