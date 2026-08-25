"""All business rules live in the view."""

from __future__ import annotations

from .models import Customer, Order, OrderLine, Product


def create_order(request):  # type: ignore[no-untyped-def]
    customer = Customer.objects.get(id=request.POST["customer_id"])
    country = request.POST.get("country", "US")
    total = 0
    order = Order.objects.create(
        customer=customer,
        status="open",
        total_cents=0,
        tax_cents=0,
        country=country,
    )
    for sku, qty in request.POST.getlist("items"):
        product = Product.objects.get(sku=sku)
        unit = product.price_cents
        if customer.vip:
            unit = int(unit * 0.9)
        if int(qty) >= 10:
            unit = int(unit * 0.95)
        if product.stock < int(qty):
            order.status = "rejected"
            order.save()
            return {"error": "stock"}
        product.stock -= int(qty)
        product.save()
        OrderLine.objects.create(order=order, product=product, qty=int(qty), unit_cents=unit)
        total += unit * int(qty)
    tax = int(total * (0.21 if country == "AR" else 0.07))
    order.total_cents = total + tax
    order.tax_cents = tax
    order.status = "paid"
    order.save()
    return {"id": order.id, "total": order.total_cents}


def void_order(request, pk: int):  # type: ignore[no-untyped-def]
    order = Order.objects.get(id=pk)
    order.status = "void"
    order.save()
    for line in OrderLine.objects.filter(order=order):
        line.product.stock += line.qty
        line.product.save()
    return {"ok": True}
