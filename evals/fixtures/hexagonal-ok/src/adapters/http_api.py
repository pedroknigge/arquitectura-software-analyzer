from __future__ import annotations

from typing import Any, Callable

from ..application.place_order import PlaceOrder


def handle_place(use_case: PlaceOrder, body: dict[str, Any]) -> dict[str, Any]:
    items = [
        (str(row["sku"]), int(row["qty"]), int(row["unit_cents"]))
        for row in body.get("items") or []
    ]
    order = use_case.execute(str(body["customer_id"]), items)
    return {"id": order.id, "status": order.status, "subtotal": order.subtotal()}


Handler = Callable[[dict[str, Any]], dict[str, Any]]
