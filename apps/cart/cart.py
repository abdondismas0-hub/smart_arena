from decimal import Decimal
from apps.products.models import Product

CART_SESSION_ID = "smart_arena_cart"


class Cart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get(CART_SESSION_ID)
        if cart is None:
            cart = self.session[CART_SESSION_ID] = {}
        self.cart = cart

    def add(self, product, quantity=1, override_quantity=False):
        product_id = str(product.id)
        if product_id not in self.cart:
            self.cart[product_id] = {
                "quantity": 0,
                "price": str(product.price),
            }

        if override_quantity:
            new_qty = max(0, int(quantity))
        else:
            new_qty = self.cart[product_id]["quantity"] + int(quantity)

        # Hakikisha haizidi stoo iliyopo
        if product.stock > 0:
            new_qty = min(new_qty, product.stock)

        if new_qty <= 0:
            self.remove(product)
        else:
            self.cart[product_id]["quantity"] = new_qty
            self.cart[product_id]["price"] = str(product.price)
            self.save()

    def remove(self, product):
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()

    def save(self):
        self.session.modified = True

    def clear(self):
        if CART_SESSION_ID in self.session:
            del self.session[CART_SESSION_ID]
            self.save()

    def __iter__(self):
        product_ids = self.cart.keys()
        products = Product.objects.filter(
            id__in=product_ids,
            is_available=True,
        ).select_related("category")

        cart_copy = {k: v.copy() for k, v in self.cart.items()}

        for product in products:
            item = cart_copy[str(product.id)]
            item["product"] = product
            item["price"] = Decimal(item["price"])
            item["total_price"] = item["price"] * item["quantity"]
            yield item

    def __len__(self):
        return sum(item["quantity"] for item in self.cart.values())

    def get_total_price(self):
        total = Decimal("0.00")
        for item in self.cart.values():
            total += Decimal(item["price"]) * item["quantity"]
        return total

        