from decimal import Decimal
from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.cart.cart import Cart
from apps.products.models import Product
from .forms import OrderCreateForm, ShippingRequestForm
from .models import Order, OrderItem, ShippingCompany, ShippingRequest, ShippingSetting
from .services import build_whatsapp_url, get_store_whatsapp_config, mark_order_paid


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


def _can_access_shipping_request(request, shipping_req):
    user = getattr(request, "user", None)
    is_owner = user and user.is_authenticated and (
        shipping_req.user_id == user.id or user.is_staff
    )
    is_session_req = request.session.get("last_shipping_request_id") == shipping_req.id
    return is_owner or is_session_req


def shipping_request_view(request):
    shipping_setting = ShippingSetting.get_solo()
    active_companies = ShippingCompany.objects.filter(is_active=True)
    is_service_active = bool(shipping_setting.is_shipping_available and active_companies.exists())

    linked_order = None
    order_id_param = request.POST.get("order_id") or request.GET.get("order")
    if order_id_param and str(order_id_param).isdigit():
        candidate = Order.objects.filter(id=int(order_id_param)).first()
        if candidate and _can_access_order(request, candidate):
            linked_order = candidate

    if request.method == "POST":
        if not is_service_active:
            messages.warning(
                request,
                "Samahani, huduma ya kuchagua makampuni ya usafirishaji haipo kwa sasa.",
            )
            return redirect("orders:shipping")

        form = ShippingRequestForm(request.POST)
        if form.is_valid():
            shipping_req = form.save(commit=False)
            if request.user.is_authenticated:
                shipping_req.user = request.user
            if linked_order:
                shipping_req.order = linked_order
                if not shipping_req.order_reference:
                    shipping_req.order_reference = f"Oda #{linked_order.id}"
            shipping_req.save()

            request.session["last_shipping_request_id"] = shipping_req.id
            request.session[f"auto_wa_ship_{shipping_req.id}"] = True
            request.session.modified = True
            messages.success(
                request,
                f"Ombi la usafirishaji #SHIP-{shipping_req.id} limehifadhiwa! Bofya kutuma taarifa WhatsApp kwa mrejesho wa haraka.",
            )
            return redirect("orders:shipping_sent", request_id=shipping_req.id)
    else:
        initial_data = {}
        first_company = active_companies.first()
        if first_company:
            initial_data["shipping_company"] = first_company
        if linked_order:
            initial_data["customer_name"] = linked_order.full_name
            initial_data["customer_phone"] = linked_order.phone
            initial_data["destination_region"] = linked_order.region
            initial_data["destination_address"] = linked_order.address
            initial_data["order_reference"] = f"Oda #{linked_order.id}"
        elif request.user.is_authenticated:
            initial_data["customer_name"] = request.user.get_full_name() or request.user.username
            if getattr(request.user, "phone", ""):
                initial_data["customer_phone"] = request.user.phone
        form = ShippingRequestForm(initial=initial_data)

    context = {
        "shipping_setting": shipping_setting,
        "active_companies": active_companies,
        "is_service_active": is_service_active,
        "linked_order": linked_order,
        "form": form,
    }
    return render(request, "orders/shipping.html", context)


def shipping_request_sent(request, request_id):
    shipping_req = get_object_or_404(
        ShippingRequest.objects.select_related("shipping_company", "order"),
        id=request_id,
    )

    if not _can_access_shipping_request(request, shipping_req):
        messages.error(request, "Huna ruhusa ya kufungua kumbukumbu hii ya usafirishaji.")
        return redirect("orders:shipping")

    wa_config = get_store_whatsapp_config()
    target_phone = shipping_req.shipping_company.whatsapp_number or wa_config["number"]
    wa_message = shipping_req.build_whatsapp_message()
    whatsapp_url = build_whatsapp_url(target_phone, wa_message)
    auto_open_whatsapp = bool(request.session.pop(f"auto_wa_ship_{shipping_req.id}", False))

    context = {
        "shipping_req": shipping_req,
        "whatsapp_url": whatsapp_url,
        "wa_message": wa_message,
        "auto_open_whatsapp": auto_open_whatsapp,
    }
    return render(request, "orders/shipping_sent.html", context)
