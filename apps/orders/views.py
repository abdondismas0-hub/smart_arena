from decimal import Decimal
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.cart.cart import Cart
from apps.products.models import Product
from .forms import OrderCreateForm
from .models import Order, OrderItem
from .services import mark_order_paid


def _can_access_order(request, order):
    user = getattr(request, "user", None)
    is_owner = user and user.is_authenticated and (
        order.user_id == user.id or user.is_staff
    )
    is_session_order = request.session.get("last_order_id") == order.id
    return is_owner or is_session_order


def order_create(request):
    cart = Cart(request)

    if len(cart) == 0:
        messages.warning(request, "Kikapu chako kiko tupu. Ongeza bidhaa kabla ya kwenda checkout.")
        return redirect("products:product_list")

    user = getattr(request, "user", None)

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    order = form.save(commit=False)
                    if user and user.is_authenticated:
                        order.user = user
                    order.total_amount = Decimal("0.00")
                    order.save()

                    total_amount = Decimal("0.00")

                    for item in cart:
                        product = get_object_or_404(
                            Product.objects.select_for_update(),
                            id=item["product"].id,
                        )
                        qty = item["quantity"]

                        if not product.is_available or product.stock < qty:
                            raise ValueError(
                                f"Stoo ya '{product.name}' haitoshi (zimebaki {product.stock})."
                            )

                        unit_price = product.price
                        subtotal = unit_price * qty
                        total_amount += subtotal

                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=unit_price,
                            quantity=qty,
                        )

                        product.stock -= qty
                        if product.stock == 0:
                            product.is_available = False
                        product.save(update_fields=["stock", "is_available", "updated_at"])

                    order.total_amount = total_amount
                    order.save(update_fields=["total_amount", "updated_at"])

                    cart.clear()
                    request.session["last_order_id"] = order.id

                messages.success(request, f"Oda #{order.id} imetengenezwa. Kamilisha hatua ya malipo.")
                return redirect("orders:order_payment", order_id=order.id)

            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect("cart:cart_detail")
    else:
        initial_data = {}
        if user and user.is_authenticated:
            full_name = user.get_full_name() or user.username
            initial_data["full_name"] = full_name
            if getattr(user, "phone", ""):
                initial_data["phone"] = user.phone
        form = OrderCreateForm(initial=initial_data)

    context = {
        "cart": cart,
        "form": form,
    }
    return render(request, "orders/order_create.html", context)


def order_payment(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items"), id=order_id)

    if not _can_access_order(request, order):
        messages.error(request, "Huna ruhusa ya kufikia ukurasa wa malipo wa oda hii.")
        return redirect("core:home")

    return render(request, "orders/order_payment.html", {"order": order})


@require_POST
def order_confirm_payment(request, order_id):
    order = get_object_or_404(Order, id=order_id)

    if not _can_access_order(request, order):
        messages.error(request, "Huna ruhusa ya kuthibitisha malipo ya oda hii.")
        return redirect("core:home")

    if order.status == Order.Status.CANCELLED:
        messages.error(request, "Oda hii ilishaghairiwa.")
        return redirect("orders:order_created", order_id=order.id)

    # Hifadhi namba ya muamala (transaction_code) ikiwa imetolewa na mteja
    transaction_code = request.POST.get("transaction_code", "").strip()
    if transaction_code:
        order.transaction_code = transaction_code
        order.save(update_fields=["transaction_code", "updated_at"])

    if order.payment_method == Order.PaymentMethod.MOBILE_MONEY:
        # USALAMA: Mteja hawezi kujithibitishia malipo kuwa is_paid=True mwenyewe!
        # Mfumo unarekodi oda kama PENDING hadi Admin ahakiki pesa kwenye Lipa Namba/Akaunti.
        messages.success(
            request,
            f"Taarifa za oda #{order.id} zimepokelewa! Msimamizi anahakiki muamala wako kabla ya kuanza usafirishaji.",
        )
    else:
        messages.info(
            request,
            f"Oda #{order.id} imesajiliwa kikamilifu kwa malipo ya {order.get_payment_method_display()}.",
        )

    return redirect("orders:order_created", order_id=order.id)


def order_created(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items"), id=order_id)

    if not _can_access_order(request, order):
        messages.error(request, "Huna ruhusa ya kuona maelezo ya oda hii.")
        return redirect("core:home")

    return render(request, "orders/order_created.html", {"order": order})
