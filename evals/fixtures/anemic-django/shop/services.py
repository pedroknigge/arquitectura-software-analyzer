"""Anemic service: pass-through to ORM."""

from __future__ import annotations

from .models import Order


def get_order(pk: int) -> Order:
    return Order.objects.get(id=pk)
