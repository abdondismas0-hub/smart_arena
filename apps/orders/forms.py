from django import forms
from .models import Order, ShippingCompany, ShippingRequest


_INPUT_CLASS = (
    "w-full px-4 py-3 rounded-xl border border-slate-300 focus:border-emerald-500 "
    "focus:ring-2 focus:ring-emerald-200 text-slate-800 placeholder-slate-400 "
    "text-sm transition outline-none bg-white"
)


class OrderCreateForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ["full_name", "phone", "region", "address", "payment_method"]
        labels = {
            "full_name": "Jina Kamili la Mpokeaji",
            "phone": "Namba ya Simu",
            "region": "Mkoa / Wilaya",
            "address": "Anwani ya Makazi / Mtaa",
            "payment_method": "Njia ya Malipo",
        }
        widgets = {
            "full_name": forms.TextInput(attrs={
                "class": "w-full px-4 py-3 rounded-xl border border-slate-300 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200 text-slate-800 placeholder-slate-400 text-sm transition outline-none bg-white",
                "placeholder": "Mfano: Juma Rashid Mwinyi",
                "required": "true",
            }),
            "phone": forms.TextInput(attrs={
                "class": "w-full px-4 py-3 rounded-xl border border-slate-300 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200 text-slate-800 placeholder-slate-400 text-sm transition outline-none bg-white",
                "placeholder": "Mfano: 0712 345 678 au +255 7XX XXX XXX",
                "required": "true",
            }),
            "region": forms.TextInput(attrs={
                "class": "w-full px-4 py-3 rounded-xl border border-slate-300 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200 text-slate-800 placeholder-slate-400 text-sm transition outline-none bg-white",
                "placeholder": "Mfano: Dar es Salaam, Kinondoni",
                "required": "true",
            }),
            "address": forms.TextInput(attrs={
                "class": "w-full px-4 py-3 rounded-xl border border-slate-300 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200 text-slate-800 placeholder-slate-400 text-sm transition outline-none bg-white",
                "placeholder": "Mfano: Mtaa wa Biafra, Karibu na Msikiti / Nyumba Na. 14",
                "required": "true",
            }),
            "payment_method": forms.Select(attrs={
                "id": "id_payment_method",
                "class": "w-full px-4 py-3 rounded-xl border border-slate-300 focus:border-emerald-500 focus:ring-2 focus:ring-emerald-200 text-slate-800 text-sm transition outline-none bg-white font-medium cursor-pointer",
            }),
        }


class ShippingRequestForm(forms.ModelForm):
    shipping_company = forms.ModelChoiceField(
        queryset=ShippingCompany.objects.none(),
        empty_label=None,
        label="Chagua Kampuni ya Usafirishaji",
        widget=forms.Select(attrs={
            "id": "id_shipping_company",
            "class": f"{_INPUT_CLASS} font-semibold cursor-pointer",
        }),
    )

    class Meta:
        model = ShippingRequest
        fields = [
            "shipping_company",
            "customer_name",
            "customer_phone",
            "destination_region",
            "destination_address",
            "order_reference",
            "package_notes",
        ]
        labels = {
            "customer_name": "Jina Kamili la Mpokeaji",
            "customer_phone": "Namba ya Simu (WhatsApp/Mawasiliano)",
            "destination_region": "Mkoa / Wilaya Unakoenda Mzigo",
            "destination_address": "Mtaa / Eneo / Kituo cha Kupokelea",
            "order_reference": "Namba ya Oda au Jina la Bidhaa (Hiari)",
            "package_notes": "Maelezo ya Ziada ya Usafirishaji (Hiari)",
        }
        widgets = {
            "customer_name": forms.TextInput(attrs={
                "class": _INPUT_CLASS,
                "placeholder": "Mfano: Abdon Dismas",
                "required": "true",
            }),
            "customer_phone": forms.TextInput(attrs={
                "class": _INPUT_CLASS,
                "placeholder": "Mfano: 0712 345 678 au +255 7XX XXX XXX",
                "required": "true",
            }),
            "destination_region": forms.TextInput(attrs={
                "class": _INPUT_CLASS,
                "placeholder": "Mfano: Arusha, Mwanza, Mbeya, Dar es Salaam",
                "required": "true",
            }),
            "destination_address": forms.TextInput(attrs={
                "class": _INPUT_CLASS,
                "placeholder": "Mfano: Stendi Kuu / Mtaa wa Kijenge",
                "required": "true",
            }),
            "order_reference": forms.TextInput(attrs={
                "class": _INPUT_CLASS,
                "placeholder": "Mfano: Oda #14 au Smart Watch",
            }),
            "package_notes": forms.Textarea(attrs={
                "class": _INPUT_CLASS,
                "rows": 3,
                "placeholder": "Mfano: Nipigiwe simu kabla ya kutuma / nataka kufika leo...",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["shipping_company"].queryset = ShippingCompany.objects.filter(is_active=True)
