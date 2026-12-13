from django.contrib import admin, messages
from django.utils import timezone
from .models import Order, OrderItem, ShippingCompany, ShippingRequest, ShippingSetting
from .services import get_store_whatsapp_config, mark_order_paid, restore_order_stock


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("subtotal",)

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ()
        return ("subtotal",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "full_name",
        "phone",
        "region",
        "payment_method",
        "transaction_code",
        "total_amount",
        "is_paid",
        "stock_restored",
        "status",
        "created_at",
    )
    list_filter = ("status", "is_paid", "payment_method", "stock_restored", "region", "created_at")
    list_editable = ("is_paid", "status")
    search_fields = ("id", "full_name", "phone", "address")
    inlines = [OrderItemInline]
    actions = ["action_mark_paid", "action_cancel_and_restore_stock"]

    def save_model(self, request, obj, form, change):
        if obj.is_paid and not obj.paid_at:
            obj.paid_at = timezone.now()
        super().save_model(request, obj, form, change)
        if obj.status == Order.Status.CANCELLED and not obj.stock_restored:
            restore_order_stock(obj)

    @admin.action(description="Thibitisha malipo kwa oda zilizochaguliwa")
    def action_mark_paid(self, request, queryset):
        count = 0
        for order in queryset:
            mark_order_paid(order)
            count += 1
        self.message_user(request, f"Oda {count} zimethibitishwa kuwa zimelipwa.", messages.SUCCESS)

    @admin.action(description="Ghairi oda na rudisha stoo ya bidhaa")
    def action_cancel_and_restore_stock(self, request, queryset):
        restored_orders = 0
        for order in queryset:
            order.status = Order.Status.CANCELLED
            order.save(update_fields=["status", "updated_at"])
            if restore_order_stock(order):
                restored_orders += 1
        self.message_user(
            request,
            f"Oda zimeghairiwa na stoo imerudishwa kwa oda {restored_orders}.",
            messages.INFO,
        )


@admin.register(ShippingSetting)
class ShippingSettingAdmin(admin.ModelAdmin):
    list_display = ("__str__", "is_shipping_available", "store_whatsapp_number", "updated_at")
    list_editable = ("is_shipping_available", "store_whatsapp_number")

    def has_add_permission(self, request):
        return not ShippingSetting.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        ShippingSetting.get_solo()
        wa_cfg = get_store_whatsapp_config()
        if not wa_cfg["number"]:
            messages.warning(
                request,
                "Hujaweka namba ya WhatsApp bado! Bonyeza hapa chini kuingiza 'Namba ya WhatsApp ya Duka' (mf. 255712345678) ili kitufe cha WhatsApp na usafirishaji vitume ujumbe kwako.",
            )
        return super().changelist_view(request, extra_context=extra_context)


@admin.register(ShippingCompany)
class ShippingCompanyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "coverage_areas",
        "estimated_delivery",
        "estimated_cost",
        "whatsapp_number",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "created_at")
    list_editable = ("is_active", "estimated_cost")
    search_fields = ("name", "coverage_areas", "description")
    actions = ["action_activate_companies", "action_deactivate_companies"]

    @admin.action(description="Washa (Activate) makampuni yaliyochaguliwa")
    def action_activate_companies(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"Makampuni {updated} yamewashwa.", messages.SUCCESS)

    @admin.action(description="Zima (Not available) makampuni yaliyochaguliwa")
    def action_deactivate_companies(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"Makampuni {updated} yamezimwa.", messages.INFO)


@admin.register(ShippingRequest)
class ShippingRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "customer_name",
        "customer_phone",
        "shipping_company",
        "destination_region",
        "order",
        "status",
        "created_at",
    )
    list_filter = ("status", "shipping_company", "destination_region", "created_at")
    list_editable = ("status",)
    search_fields = ("id", "customer_name", "customer_phone", "destination_region", "destination_address", "order_reference")
    readonly_fields = ("created_at", "updated_at")
