from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from apps.products.models import Product
from .cart import Cart


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/cart_detail.html", {"cart": cart})


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id, is_available=True)

    if not product.in_stock:
        messages.error(request, f"Samahani, '{product.name}' imeisha stoo.")
        return redirect("products:product_detail", slug=product.slug)

    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1

    override = request.POST.get("override") == "1"
    cart.add(product=product, quantity=quantity, override_quantity=override)

    if override:
        messages.success(request, f"Idadi ya '{product.name}' imesasishwa.")
    else:
        messages.success(request, f"'{product.name}' imeongezwa kwenye kikapu.")

    next_url = request.POST.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect("cart:cart_detail")


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    cart.remove(product)
    messages.info(request, f"'{product.name}' imeondolewa kwenye kikapu.")
    return redirect("cart:cart_detail")