from django.contrib import admin, messages
from django.utils import timezone
from .models import Order, OrderItem
from .services import mark_order_paid, restore_order_stock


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
