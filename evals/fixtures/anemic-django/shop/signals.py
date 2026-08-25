"""Behavior pushed out of the model into signals."""

from __future__ import annotations

from .models import Order


def order_saved(sender, instance: Order, **kwargs: object) -> None:
    if instance.status == "paid" and instance.total_cents < 0:
        instance.status = "invalid"
        instance.save()
    if instance.country == "AR" and instance.tax_cents == 0:
        instance.tax_cents = int(instance.total_cents * 0.21)
        instance.save()
