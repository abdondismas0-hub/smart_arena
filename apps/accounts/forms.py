from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

User = get_user_model()


class UserRegisterForm(UserCreationForm):
    first_name = forms.CharField(
        required=False,
        label="Jina la Kwanza",
        widget=forms.TextInput(attrs={"placeholder": "Mfano: Juma"}),
    )
    last_name = forms.CharField(
        required=False,
        label="Jina la Ukoo / Pili",
        widget=forms.TextInput(attrs={"placeholder": "Mfano: Mwinyi"}),
    )
    email = forms.EmailField(
        required=True,
        label="Barua Pepe (Email)",
        widget=forms.EmailInput(attrs={"placeholder": "mfano@smartarena.co.tz"}),
    )
    phone = forms.CharField(
        required=True,
        max_length=20,
        label="Namba ya Simu",
        widget=forms.TextInput(attrs={"placeholder": "+255 7XX XXX XXX"}),
    )

    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "email", "phone", "password1", "password2"]
        labels = {
            "username": "Jina la Mtumiaji (Username)",
        }

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Akaunti yenye barua pepe hii tayari ipo.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"].strip().lower()
        user.phone = self.cleaned_data["phone"].strip()
        # Usalama: Kila anayejisajili hapa ni CUSTOMER pekee
        user.role = User.Role.CUSTOMER
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(
        label="Username au Email",
        widget=forms.TextInput(attrs={"autofocus": True, "placeholder": "Ingiza username au email"}),
    )

    def clean_username(self):
        value = self.cleaned_data.get("username", "").strip()
        # Ikiwa mtumiaji kaweka email, tunaitafuta username yake halisi
        if "@" in value:
            matched_user = User.objects.filter(email__iexact=value).first()
            if matched_user:
                return matched_user.username
        return value