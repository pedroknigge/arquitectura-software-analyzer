from __future__ import annotations

import unittest

from src.adapters.sql_order_repo import InMemoryOrderRepo
from src.application.place_order import PlaceOrder
from src.domain.order import OrderError
from src.domain.ports import IdGenerator


class FixedIds(IdGenerator):
    def next_id(self) -> str:
        return "ord-1"


class PlaceOrderTests(unittest.TestCase):
    def test_places_and_persists(self) -> None:
        repo = InMemoryOrderRepo()
        result = PlaceOrder(repo, FixedIds()).execute("c1", [("sku-a", 2, 100)])
        self.assertEqual(result.status, "placed")
        self.assertEqual(repo.get("ord-1").subtotal(), 200)

    def test_empty_rejected(self) -> None:
        with self.assertRaises(OrderError):
            PlaceOrder(InMemoryOrderRepo(), FixedIds()).execute("c1", [])


if __name__ == "__main__":
    unittest.main()
