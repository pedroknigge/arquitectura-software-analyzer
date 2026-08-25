"""Fat / anemic models: data bags, no invariants."""

from __future__ import annotations


class Model:
    objects = None


class CharField:
    def __init__(self, max_length: int = 255, **kwargs: object) -> None:
        self.max_length = max_length


class IntegerField:
    def __init__(self, **kwargs: object) -> None:
        pass


class ForeignKey:
    def __init__(self, to: object, **kwargs: object) -> None:
        self.to = to


class BooleanField:
    def __init__(self, default: bool = False) -> None:
        self.default = default


class Customer(Model):
    email = CharField(max_length=255)
    name = CharField(max_length=255)
    vip = BooleanField(default=False)
    org_id = IntegerField()

    class Meta:
        db_table = "customers"


class Product(Model):
    sku = CharField(max_length=64)
    name = CharField(max_length=255)
    price_cents = IntegerField()
    stock = IntegerField()

    class Meta:
        db_table = "products"


class Order(Model):
    customer = ForeignKey(Customer, on_delete="CASCADE")
    status = CharField(max_length=32)
    total_cents = IntegerField()
    tax_cents = IntegerField()
    country = CharField(max_length=2)

    class Meta:
        db_table = "orders"


class OrderLine(Model):
    order = ForeignKey(Order, on_delete="CASCADE")
    product = ForeignKey(Product, on_delete="CASCADE")
    qty = IntegerField()
    unit_cents = IntegerField()

    class Meta:
        db_table = "order_lines"
