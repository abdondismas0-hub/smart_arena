import json
import time
from django.shortcuts import render, redirect
from django.views.decorators.http import require_POST, require_GET
from django.http import JsonResponse
from django.contrib import messages
from apps.products.models import Category, Product
from .ai_assistant import ask_smart_arena_ai


def home(request):
    categories = Category.objects.filter(is_active=True)
    active_products = Product.objects.filter(
        is_available=True,
        category__is_active=True,
    ).select_related("category").order_by("-created_at")

    hero_slides = list(active_products[:5])
    featured_products = active_products[:8]

    context = {
        "categories": categories,
        "hero_slides": hero_slides,
        "featured_products": featured_products,
        "ai_answer": request.session.pop("ai_answer", None),
        "ai_question": request.session.pop("ai_question", ""),
    }
    return render(request, "core/home.html", context)


@require_POST
def ai_advisor(request):
    """Traditional POST form handler (legacy/home page fallback)"""
    question = request.POST.get("question", "").strip()
    if not question:
        messages.warning(request, "Tafadhali andika swali au unachotafuta kabla ya kutuma.")
        return redirect("core:home")

    history = request.session.get("ai_chat_history", [])

    try:
        answer = ask_smart_arena_ai(user_message=question, history=history)
        history.append({"role": "user", "text": question})
        history.append({"role": "model", "text": answer})
        request.session["ai_chat_history"] = history[-12:]
        request.session["ai_question"] = question
        request.session["ai_answer"] = answer
        request.session.modified = True
    except Exception:
        messages.error(
            request,
            "Kumekuwa na hitilafu ya muda kwenye msaidizi wa AI. Tafadhali jaribu tena.",
        )

    return redirect("core:home")


@require_POST
def ai_chat_api(request):
    """
    Modern JSON Chat API endpoint supporting interactive multi-turn chat sessions
    with product context and session persistence.
    """
    try:
        if request.content_type == "application/json":
            payload = json.loads(request.body.decode("utf-8") or "{}")
        else:
            payload = request.POST
    except Exception:
        payload = {}

    action = payload.get("action", "").strip()
    if action == "clear":
        request.session["ai_chat_history"] = []
        request.session.modified = True
        return JsonResponse({
            "success": True,
            "message": "Mazungumzo yamefutwa.",
            "history": []
        })

    message = payload.get("message", "").strip()
    if not message:
        return JsonResponse({"success": False, "error": "Ujumbe hauwezi kuwa mtupu."}, status=400)

    # USALAMA 1: Zuia ujumbe mrefu mno unaoweza kutumika kwa DoS au kuongeza gharama za API
    if len(message) > 600:
        return JsonResponse({
            "success": False,
            "error": "Ujumbe ni mrefu mno (kikomo ni herufi 600). Tafadhali fupisha swali lako."
        }, status=400)

    # USALAMA 2: Rate Limiting kwa session ili kuzuia automated bots (kikomo: maombi 12 kwa dakika)
    now = time.time()
    chat_timestamps = request.session.get("ai_chat_timestamps", [])
    chat_timestamps = [t for t in chat_timestamps if now - t < 60]
    if len(chat_timestamps) >= 12:
        return JsonResponse({
            "success": False,
            "error": "Umetuma maswali mengi kwa haraka mno. Tafadhali subiri sekunde chache kabla ya kuuliza tena."
        }, status=429)

    chat_timestamps.append(now)
    request.session["ai_chat_timestamps"] = chat_timestamps
    request.session.modified = True

    product_id = payload.get("product_id")
    product = None
    if product_id:
        try:
            product = Product.objects.filter(id=product_id).select_related("category").first()
        except Exception:
            product = None

    history = request.session.get("ai_chat_history", [])

    try:
        reply = ask_smart_arena_ai(user_message=message, history=history, product=product)

        # Update session history
        history.append({"role": "user", "text": message})
        history.append({"role": "model", "text": reply})
        request.session["ai_chat_history"] = history[-12:]
        request.session.modified = True

        return JsonResponse({
            "success": True,
            "reply": reply,
            "history": request.session["ai_chat_history"],
        })
    except Exception as e:
        return JsonResponse({
            "success": False,
            "error": "Hitilafu ya mawasiliano na AI: " + str(e),
        }, status=500)


@require_GET
def ai_chat_history(request):
    """Return active session chat history"""
    history = request.session.get("ai_chat_history", [])
    return JsonResponse({"success": True, "history": history})
