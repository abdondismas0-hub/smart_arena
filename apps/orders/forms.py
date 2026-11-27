from django import forms
from .models import Order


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
