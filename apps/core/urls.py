from django.urls import path
from . import views

app_name = "core"

urlpatterns = [
    path("", views.home, name="home"),
    path("ai-advisor/", views.ai_advisor, name="ai_advisor"),
    path("api/ai/chat/", views.ai_chat_api, name="ai_chat_api"),
    path("api/ai/history/", views.ai_chat_history, name="ai_chat_history"),
]
