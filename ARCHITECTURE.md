# SMART ARENA - System Architecture & Documentation

## 1. Muhtasari wa Mradi (Project Overview)
- **Jina la Mfumo:** Smart Arena
- **Aina:** E-Commerce Web Application (Single-Vendor MVP, Scalable to Multi-Vendor)
- **Teknolojia:** Python, Django 6.x, SQLite (Development), HTML5/CSS3 (Responsive Layout)

---

## 2. Muundo wa Mradi (Project Structure & Modular Apps)

```text
smart_arena/
├── manage.py
├── requirements.txt
├── ARCHITECTURE.md
├── db.sqlite3
├── config/                      # Project Configuration
│   ├── settings.py              # Core settings, Installed Apps, Templates, Context Processors
│   ├── urls.py                  # Root URLconf (aggregates app URLs)
│   ├── wsgi.py
│   └── asgi.py
├── apps/                        # Modular Applications Folder
│   ├── __init__.py
│   ├── core/                    # General & landing pages (Home, About, Contact)
│   │   ├── views.py
│   │   └── urls.py
│   ├── accounts/                # Custom User, authentication, profile & address
│   │   ├── models.py            # User (AbstractUser), ShippingAddress
│   │   └── admin.py             # UserAdmin (Custom fields: phone, role), ShippingAddressAdmin
│   ├── products/                # Product catalogue, categories & inventory
│   │   ├── models.py            # Category, Product (slugified, stock, pricing)
│   │   ├── views.py             # product_list, product_detail
│   │   ├── urls.py
│   │   └── admin.py             # CategoryAdmin, ProductAdmin
│   ├── cart/                    # Shopping cart management
│   │   ├── cart.py              # Session-backed Cart class (add, remove, total, __iter__, __len__)
│   │   └── context_processors.py# Global cart context processor ('apps.cart.context_processors.cart')
│   └── orders/                  # Orders & checkout processing
├── templates/                   # Global Template Directory (DIRS = [BASE_DIR / 'templates'])
│   ├── base.html                # Master HTML layout, navigation & styles
│   ├── core/
│   │   └── home.html            # Landing page (Categories & Featured Products)
│   └── products/
│       ├── product_list.html    # Product listing & search
│       └── product_detail.html  # Single product view & stock display
├── static/                      # CSS, JS, Images (STATICFILES_DIRS)
└── media/                       # Uploaded files (Product images, etc.)
```

---

## 3. Database & ERD Notes
1. **Category $\rightarrow$ Product (One-to-Many):**
   - Kila `Product` inamilikiwa na `Category` moja.
   - `Product.slug` na `Category.slug` zinatengenezwa kiotomatiki kwa `slugify`.
2. **User $\rightarrow$ ShippingAddress (One-to-Many):**
   - `User` inarithi kutoka `AbstractUser` (`AUTH_USER_MODEL = "accounts.User"`).
   - Inajumuisha nafasi za ziada: `role` (CUSTOMER, ADMIN) na `phone`.
   - `ShippingAddress` inashikamana na `User` kwa `ForeignKey(CASCADE)`.
3. **Cart (Session-Backed):**
   - Mkokoteni hauhifadhiwi kwenye database moja kwa moja; unatumia `request.session['smart_arena_cart']`.
   - Inajumuisha hesabu ya `quantity`, `price`, ukaguzi wa `stock`, `__len__`, na `get_total_price()`.

---

## 4. Usanidi wa Context Processors & Templates

### Context Processors (`config/settings.py`)
Mkokoteni unafanywa kupatikana katika templates zote bila kuingizwa kwa mkono kwenye kila view kwa kutumia:
```python
TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.cart.context_processors.cart',
            ],
        },
    },
]
```
Kwenye template yoyote (`base.html`, nk.), unaweza kutumia `{{ cart }}` au `{{ cart|length }}`.

---

## 5. Ramani ya URL (URL Routing Map)
- `/` $\rightarrow$ `apps.core.urls` $\rightarrow$ `views.home` (name: `core:home`)
- `/products/` $\rightarrow$ `apps.products.urls` $\rightarrow$ `views.product_list` (name: `products:product_list`)
- `/products/category/<slug>/` $\rightarrow$ `apps.products.urls` $\rightarrow$ `views.product_list` (name: `products:product_by_category`)
- `/products/<slug>/` $\rightarrow$ `apps.products.urls` $\rightarrow$ `views.product_detail` (name: `products:product_detail`)
- `/admin/` $\rightarrow$ Django Admin Dashboard

---

## 6. Hatua Zilizokamilika (Changelog)
- [x] Kuunda Virtual Environment na kusakinisha Django & Pillow.
- [x] Kuweka muundo wa mafaili (Project & Modular Apps structure chini ya `apps/`).
- [x] Kusanidi `settings.py` (Installed Apps, Templates, Static, na Media files).
- [x] Kuchora ERD na kuandika models za `products` na `accounts` (`User` na `ShippingAddress`).
- [x] Kusanidi `AUTH_USER_MODEL = 'accounts.User'` na kutengeneza/kuendesha migrations (`makemigrations` & `migrate`).
- [x] Kusajili models za `accounts` na `products` kwenye Django Admin kwa uboreshaji (filters, search, fieldsets).
- [x] Kutengeneza session-backed `Cart` class na `apps.cart.context_processors.cart`.
- [x] Kurekebisha muundo wa saraka ya `templates/` (`base.html`, `core/home.html`, `products/product_list.html`, `products/product_detail.html`).
- [x] Kuunganisha URLs za `core` na `products` kwenye mfumo mkuu (`config/urls.py`).
- [x] Kusanidi `python-dotenv` na `.env` kwa ajili ya usalama wa siri (`GEMINI_API_KEY`, `SECRET_KEY`) pamoja na `.gitignore`.
- [x] Kusanidi na kusakinisha `whitenoise` kwa ajili ya kuongeza kasi (high speed compression & caching) ya static files.
- [x] Kuweka ulinzi wa HTTPS, SSL Redirect, HSTS, na Secure Cookies (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_PROXY_SSL_HEADER`) wakati `DEBUG=False`.
