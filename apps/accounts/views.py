from django.shortcuts import render

# Create your views here.
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from apps.orders.models import Order
from .forms import UserLoginForm, UserProfileUpdateForm, UserRegisterForm


def _get_safe_redirect_url(request, fallback_url="accounts:dashboard"):
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return fallback_url


def register_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = UserRegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f"Karibu Smart Arena, {user.username}! Akaunti yako imefunguliwa.")
            return redirect(_get_safe_redirect_url(request))
    else:
        form = UserRegisterForm()

    return render(request, "accounts/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard")

    if request.method == "POST":
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            display_name = user.get_full_name() or user.username
            messages.success(request, f"Karibu tena, {display_name}!")
            return redirect(_get_safe_redirect_url(request))
        else:
            # Ujumbe wa jumla bila kufichua kama username ipo au password ndiyo mbovu
            messages.error(request, "Taarifa za kuingia si sahihi. Tafadhali jaribu tena.")
    else:
        form = UserLoginForm(request)

    return render(request, "accounts/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "Umetoka kwenye akaunti yako kwa usalama.")
    return redirect("core:home")


@login_required
def dashboard_view(request):
    if request.method == "POST" and "update_profile" in request.POST:
        profile_form = UserProfileUpdateForm(request.POST, instance=request.user)
        if profile_form.is_valid():
            user = profile_form.save(commit=False)
            user.first_name = profile_form.cleaned_data["first_name"].strip().title()
            user.last_name = profile_form.cleaned_data["last_name"].strip().title()
            user.phone = profile_form.cleaned_data["phone"].strip()
            user.save()
            messages.success(request, f"Wasifu wako umesasishwa kikamilifu! Jina lako kamili ni: {user.get_full_name()}.")
            return redirect("accounts:dashboard")
    else:
        profile_form = UserProfileUpdateForm(instance=request.user)

    orders = Order.objects.filter(user=request.user).prefetch_related("items")
    context = {
        "orders": orders,
        "profile_form": profile_form,
    }
    return render(request, "accounts/dashboard.html", context)


@login_required
def order_history_detail(request, order_id):
    if request.user.is_staff or request.user.role == request.user.Role.ADMIN:
        order = get_object_or_404(Order.objects.prefetch_related("items"), id=order_id)
    else:
        order = get_object_or_404(
            Order.objects.prefetch_related("items"),
            id=order_id,
            user=request.user,
        )
    return render(request, "accounts/order_detail.html", {"order": order})