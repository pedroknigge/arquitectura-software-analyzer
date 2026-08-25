urlpatterns = [
    ("POST", "/orders", "shop.views.create_order"),
    ("POST", "/orders/<int:pk>/void", "shop.views.void_order"),
]
