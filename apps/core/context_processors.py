from apps.orders.models import ShippingCompany
from apps.orders.services import build_whatsapp_url, get_store_whatsapp_config


def store_contact(request):
    """Hupatia templates zote namba na kiungo cha WhatsApp na hali ya huduma ya usafirishaji."""
    wa_config = get_store_whatsapp_config()
    wa_url = build_whatsapp_url(wa_config["number"], wa_config["greeting"])
    has_active_companies = False
    if wa_config["shipping_available"]:
        try:
            has_active_companies = ShippingCompany.objects.filter(is_active=True).exists()
        except Exception:
            has_active_companies = False

    return {
        "store_whatsapp_number": wa_config["number"],
        "store_whatsapp_url": wa_url,
        "shipping_service_available": wa_config["shipping_available"] and has_active_companies,
    }
