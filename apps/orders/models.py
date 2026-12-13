from django.conf import settings
from django.db import models
from apps.products.models import Product


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        CONFIRMED = "CONFIRMED", "Confirmed"
        PROCESSING = "PROCESSING", "Processing"
        SHIPPED = "SHIPPED", "Shipped"
        DELIVERED = "DELIVERED", "Delivered"
        CANCELLED = "CANCELLED", "Cancelled"

    class PaymentMethod(models.TextChoices):
        COD = "COD", "Cash on Delivery"
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile Money / Lipa Namba"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders",
    )
    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=20)
    region = models.CharField(max_length=100)
    address = models.CharField(max_length=255)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.MOBILE_MONEY,
    )
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    transaction_code = models.CharField(max_length=60, blank=True, default="", verbose_name="Kumbukumbu ya Muamala")
    stock_restored = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Order #{self.id} - {self.full_name} ({self.get_status_display()})"


class OrderItem(models.Model):
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="items",
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
    )
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return f"{self.quantity} x {self.product_name} (Order #{self.order_id})"

    @property
    def subtotal(self):
        if self.unit_price is None or self.quantity is None:
            return 0
        return self.unit_price * self.quantity


class ShippingSetting(models.Model):
    """Mipangilio mikuu ya mfumo wa usafirishaji na namba ya WhatsApp ya duka."""

    is_shipping_available = models.BooleanField(
        default=False,
        verbose_name="Washa Huduma ya Usafirishaji (Active)",
        help_text="Zima (uncheck) kuonyesha 'Not Available for Now'. Washa ukishapata na kusajili makampuni.",
    )
    unavailable_message = models.TextField(
        blank=True,
        default=(
            "Huduma ya kuchagua makampuni ya usafirishaji haipo kwa sasa (Not Available for Now). "
            "Tunaendelea kukamilisha makubaliano na makampuni bora ya usafirishaji. "
            "Kwa sasa wasiliana nasi moja kwa moja kupitia WhatsApp kwa maelekezo ya uwasilishaji."
        ),
        verbose_name="Ujumbe Ikiwa Haipo Kwa Sasa",
    )
    store_whatsapp_number = models.CharField(
        max_length=20,
        blank=True,
        default="",
        verbose_name="Namba ya WhatsApp ya Duka",
        help_text="Weka namba yako ya WhatsApp mfano 255712345678 au 0712345678.",
    )
    whatsapp_greeting = models.CharField(
        max_length=255,
        blank=True,
        default="Habari Smart Arena! Nahitaji maelekezo zaidi kuhusu bidhaa na huduma zenu.",
        verbose_name="Ujumbe wa Kuanzia Kwenye Kitufe cha WhatsApp",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Mipangilio ya Usafirishaji & WhatsApp"
        verbose_name_plural = "Mipangilio ya Usafirishaji & WhatsApp"

    @classmethod
    def get_solo(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        hali = "Inapatikana (Active)" if self.is_shipping_available else "Haipo Kwa Sasa (Not Available)"
        return f"Mipangilio ya Usafirishaji — {hali}"


class ShippingCompany(models.Model):
    """Makampuni ya usafirishaji yanayoongezwa na kusimamiwa na Admin."""

    name = models.CharField(max_length=120, unique=True, verbose_name="Jina la Kampuni")
    description = models.TextField(blank=True, verbose_name="Maelezo ya Huduma")
    coverage_areas = models.CharField(
        max_length=255,
        blank=True,
        verbose_name="Maeneo / Mikoa Wanayofika",
        help_text="Mfano: Dar es Salaam, Arusha, Mwanza, Dodoma, Mbeya",
    )
    estimated_delivery = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Muda wa Kufikisha Mzigo",
        help_text="Mfano: Masaa 24 - 48",
    )
    estimated_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Makadirio ya Gharama (TZS)",
        help_text="Weka 0 ikiwa gharama itakubaliwa WhatsApp kulingana na uzito/umbali.",
    )
    whatsapp_number = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Namba ya WhatsApp (Hiari)",
        help_text="Acha wazi ili taarifa zitumwe kwenda namba kuu ya Smart Arena.",
    )
    is_active = models.BooleanField(default=True, verbose_name="Inatumika (Active)")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Kampuni ya Usafirishaji"
        verbose_name_plural = "Makampuni ya Usafirishaji"

    def __str__(self):
        status = "Active" if self.is_active else "Imefungwa"
        return f"{self.name} ({status})"


class ShippingRequest(models.Model):
    """Maombi ya usafirishaji yanayojazwa na wateja na kutumwa WhatsApp."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Inasubiri Mrejesho"
        CONFIRMED = "CONFIRMED", "Imethibitishwa"
        IN_TRANSIT = "IN_TRANSIT", "Mzigo Upo Njiani"
        DELIVERED = "DELIVERED", "Umepokelewa"
        CANCELLED = "CANCELLED", "Imeghairiwa"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipping_requests",
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="shipping_requests",
        verbose_name="Oda Husika (Hiari)",
    )
    shipping_company = models.ForeignKey(
        ShippingCompany,
        on_delete=models.PROTECT,
        related_name="shipping_requests",
        verbose_name="Kampuni ya Usafirishaji",
    )
    customer_name = models.CharField(max_length=150, verbose_name="Jina Kamili la Mteja")
    customer_phone = models.CharField(max_length=20, verbose_name="Namba ya Simu")
    destination_region = models.CharField(max_length=100, verbose_name="Mkoa / Wilaya Unakoenda")
    destination_address = models.CharField(max_length=255, verbose_name="Anwani / Eneo / Kituo")
    order_reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Kumbukumbu ya Oda / Bidhaa",
    )
    package_notes = models.TextField(blank=True, verbose_name="Maelezo ya Ziada ya Mzigo")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Hali ya Usafirishaji",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Ombi la Usafirishaji"
        verbose_name_plural = "Maombi ya Usafirishaji"

    def build_whatsapp_message(self):
        """Huandaa ujumbe uliopangwa wa WhatsApp kwa mrejesho wa haraka."""
        lines = [
            "Habari Smart Arena! Nahitaji huduma ya usafirishaji:",
            f"- Kumbukumbu: #SHIP-{self.id}",
            f"- Kampuni: {self.shipping_company.name}",
            f"- Jina la Mteja: {self.customer_name}",
            f"- Simu: {self.customer_phone}",
            f"- Mkoa / Wilaya: {self.destination_region}",
            f"- Anwani / Kituo: {self.destination_address}",
        ]
        if self.order_id:
            lines.append(f"- Namba ya Oda: #{self.order_id}")
        elif self.order_reference:
            lines.append(f"- Oda / Bidhaa: {self.order_reference}")
        if self.package_notes:
            lines.append(f"- Maelezo ya Mzigo: {self.package_notes}")
        lines.append("Tafadhali naomba uthibitisho na gharama/muda wa mzigo kufika.")
        return "\n".join(lines)

    def __str__(self):
        return f"Usafirishaji #{self.id} - {self.customer_name} ({self.shipping_company.name})"
