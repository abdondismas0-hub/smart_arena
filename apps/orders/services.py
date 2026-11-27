from django.db import transaction
from django.utils import timezone
from apps.products.models import Product
from .models import Order


def restore_order_stock(order):
    """Hurudisha stoo ya bidhaa za oda iwapo oda imeghairiwa na stoo haijarudishwa bado."""
    with transaction.atomic():
        locked_order = Order.objects.select_for_update().prefetch_related("items").get(pk=order.pk)
        if locked_order.stock_restored:
            return False

        for item in locked_order.items.all():
            if item.product_id:
                product = Product.objects.select_for_update().filter(pk=item.product_id).first()
                if product:
                    product.stock += item.quantity
                    if product.stock > 0:
                        product.is_available = True
                    product.save(update_fields=["stock", "is_available", "updated_at"])

        locked_order.stock_restored = True
        locked_order.save(update_fields=["stock_restored", "updated_at"])
        return True


def mark_order_paid(order):
    """Huashiria oda kuwa imelipwa na kusasisha hali yake kama ilikuwa PENDING."""
    with transaction.atomic():
        locked_order = Order.objects.select_for_update().get(pk=order.pk)
        locked_order.is_paid = True
        if not locked_order.paid_at:
            locked_order.paid_at = timezone.now()
        if locked_order.status == Order.Status.PENDING:
            locked_order.status = Order.Status.CONFIRMED
        locked_order.save(update_fields=["is_paid", "paid_at", "status", "updated_at"])
        return locked_order