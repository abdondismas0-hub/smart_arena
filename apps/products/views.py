from django.shortcuts import render

# Create your views here.
from django.db.models import Q
from django.shortcuts import get_object_or_404, render
from .models import Category, Product


def product_list(request, category_slug=None):
    categories = Category.objects.filter(is_active=True)
    products = Product.objects.filter(
        is_available=True,
        category__is_active=True,
    ).select_related("category")

    selected_category = None
    if category_slug:
        selected_category = get_object_or_404(
            Category,
            slug=category_slug,
            is_active=True,
        )
        products = products.filter(category=selected_category)

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query) | Q(description__icontains=query)
        )

    context = {
        "categories": categories,
        "products": products,
        "selected_category": selected_category,
        "query": query,
    }
    return render(request, "products/product_list.html", context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related("category"),
        slug=slug,
        is_available=True,
        category__is_active=True,
    )
    related_products = Product.objects.filter(
        category=product.category,
        is_available=True,
    ).exclude(id=product.id)[:4]

    context = {
        "product": product,
        "related_products": related_products,
    }
    return render(request, "products/product_detail.html", context)