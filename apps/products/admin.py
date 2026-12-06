from django.conf import settings
from django.contrib import admin, messages
from .models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_available", "created_at")
    list_filter = ("category", "is_available", "created_at")
    list_editable = ("price", "stock", "is_available")
    search_fields = ("name", "description")
    prepopulated_fields = {"slug": ("name",)}

    def changelist_view(self, request, extra_context=None):
        if getattr(settings, "USE_CLOUDINARY", False):
            import cloudinary
            cloud_name = cloudinary.config().cloud_name or getattr(settings, "CLOUDINARY_CLOUD_NAME", "")
            messages.info(
                request,
                f"Cloudinary Storage imewashwa (Cloud: {cloud_name}). Picha mpya zote zinahifadhiwa Cloudinary. Kama bidhaa ya zamani ina picha iliyopotea (404), ifungue na upakie picha yake upya.",
            )
        else:
            config_err = getattr(settings, "CLOUDINARY_CONFIG_ERROR", None)
            extra = f" Sababu: {config_err}." if config_err else ""
            status_parts = [
                f"CLOUD_NAME={'IPO' if getattr(settings, 'CLOUDINARY_CLOUD_NAME', '') else 'HAIPO'}",
                f"API_KEY={'IPO' if getattr(settings, 'CLOUDINARY_API_KEY', '') else 'HAIPO'}",
                f"API_SECRET={'IPO' if getattr(settings, 'CLOUDINARY_API_SECRET', '') else 'HAIPO'}",
                f"CLOUDINARY_URL={'IPO' if getattr(settings, 'CLOUDINARY_URL', '') else 'HAIPO'}",
            ]
            messages.warning(
                request,
                f"Cloudinary HAIJAUNGANISHWA ({', '.join(status_parts)}).{extra} Weka CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, na CLOUDINARY_API_SECRET (au CLOUDINARY_URL) kwenye Render Web Service -> Environment.",
            )
        return super().changelist_view(request, extra_context=extra_context)
