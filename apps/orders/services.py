import re
from urllib.parse import quote
from django.conf import settings
from django.db import OperationalError, ProgrammingError, transaction
from django.utils import timezone
from apps.products.models import Product
from .models import Order, ShippingSetting


def format_whatsapp_number(raw_number):
    """Husafisha namba ya simu kuwa umbizo la kimataifa kwa viungo vya WhatsApp (wa.me)."""
    digits = re.sub(r"\D", "", str(raw_number or ""))
    if not digits:
        return ""
    if digits.startswith("0") and len(digits) == 10:
        return f"255{digits[1:]}"
    if len(digits) == 9 and digits[0] in ("6", "7"):
        return f"255{digits}"
    return digits


def get_store_whatsapp_config():
    """Hurejesha namba ya WhatsApp ya duka, salamu, na hali ya huduma ya usafirishaji."""
    fallback_number = format_whatsapp_number(getattr(settings, "WHATSAPP_NUMBER", ""))
    default_greeting = "Habari Smart Arena! Nahitaji maelekezo zaidi kuhusu bidhaa na huduma zenu."

    try:
        shipping_setting = ShippingSetting.objects.order_by("id").first()
    except (OperationalError, ProgrammingError):
        shipping_setting = None

    if shipping_setting:
        raw_num = shipping_setting.store_whatsapp_number or fallback_number
        return {
            "number": format_whatsapp_number(raw_num),
            "greeting": shipping_setting.whatsapp_greeting or default_greeting,
            "shipping_available": shipping_setting.is_shipping_available,
            "unavailable_message": shipping_setting.unavailable_message,
        }

    return {
        "number": fallback_number,
        "greeting": default_greeting,
        "shipping_available": False,
        "unavailable_message": (
            "Huduma ya kuchagua makampuni ya usafirishaji haipo kwa sasa (Not Available for Now)."
        ),
    }


def build_whatsapp_url(raw_number, message=""):
    """Hutengeneza kiungo salama cha https://wa.me/... chenye ujumbe ulioundwa."""
    phone = format_whatsapp_number(raw_number)
    if not phone:
        return ""
    if message:
        return f"https://wa.me/{phone}?text={quote(message)}"
    return f"https://wa.me/{phone}"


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