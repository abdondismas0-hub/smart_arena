from django.urls import path
from . import views


app_name = "orders"

urlpatterns = [
    path("create/", views.order_create, name="order_create"),
    path("payment/<int:order_id>/", views.order_payment, name="order_payment"),
    path("payment/<int:order_id>/confirm/", views.order_confirm_payment, name="order_confirm_payment"),
    path("created/<int:order_id>/", views.order_created, name="order_created"),
    path("shipping/", views.shipping_request_view, name="shipping"),
    path("shipping/sent/<int:request_id>/", views.shipping_request_sent, name="shipping_sent"),
]
