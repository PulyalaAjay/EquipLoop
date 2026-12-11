from datetime import date
from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.db import transaction

from apps.bookings.models import CreditTransaction
from apps.listings.models import Listing

User = get_user_model()


class WebLoginForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "input",
                "autocomplete": "username",
                "spellcheck": "false",
                "placeholder": "you@example.com",
            }
        )
    )
    password = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput(
            attrs={
                "class": "input",
                "autocomplete": "current-password",
            }
        ),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        email = (cleaned.get("email") or "").lower().strip()
        password = cleaned.get("password")
        if email and password:
            self.user_cache = authenticate(self.request, username=email, password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Invalid email or password.")
        return cleaned


class WebRegisterForm(forms.Form):
    full_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(
            attrs={
                "class": "input",
                "autocomplete": "name",
                "placeholder": "Aanya Sharma",
            }
        ),
    )
    neighborhood = forms.CharField(
        max_length=100,
        initial="Indiranagar",
        widget=forms.TextInput(
            attrs={
                "class": "input",
                "placeholder": "Indiranagar",
            }
        ),
    )
    email = forms.EmailField(
        widget=forms.EmailInput(
            attrs={
                "class": "input",
                "autocomplete": "username",
                "spellcheck": "false",
                "placeholder": "you@example.com",
            }
        )
    )
    password = forms.CharField(
        min_length=8,
        widget=forms.PasswordInput(
            attrs={
                "class": "input",
                "autocomplete": "new-password",
            }
        ),
    )

    def clean_email(self):
        email = self.cleaned_data["email"].lower().strip()
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    @transaction.atomic
    def save(self):
        email = self.cleaned_data["email"]
        base_username = email.split("@")[0][:24] or "member"
        username = base_username
        suffix = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{suffix}"
            suffix += 1

        user = User.objects.create_user(
            username=username,
            email=email,
            password=self.cleaned_data["password"],
            full_name=self.cleaned_data["full_name"].strip(),
            neighborhood=self.cleaned_data["neighborhood"].strip() or "Indiranagar",
            credit_balance=10,
        )
        CreditTransaction.objects.create(
            user=user,
            amount=10,
            tx_type=CreditTransaction.TxType.WELCOME_GRANT,
            description="Welcome Time-Bank starter grant",
            balance_after=user.credit_balance,
        )
        return user


class BookingRequestForm(forms.Form):
    start_date = forms.DateField(
        initial=date.today,
        widget=forms.DateInput(attrs={"type": "date", "class": "input"}),
    )
    end_date = forms.DateField(
        initial=date.today,
        widget=forms.DateInput(attrs={"type": "date", "class": "input"}),
    )
    units = forms.IntegerField(
        min_value=1,
        max_value=8,
        initial=1,
        required=False,
        widget=forms.NumberInput(attrs={"class": "input", "min": "1", "max": "8"}),
    )
    borrower_note = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "textarea",
                "rows": 3,
                "placeholder": "Briefly describe your project or preferred pickup window...",
            }
        ),
    )

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and end < start:
            self.add_error("end_date", "Return date cannot be earlier than pickup date.")
        return cleaned


class ListingCreateForm(forms.ModelForm):
    class Meta:
        model = Listing
        fields = [
            "kind",
            "category",
            "neighborhood",
            "title",
            "subtitle",
            "description",
            "credits_per_unit",
            "deposit_credits",
            "condition",
            "image",
            "image_url",
            "safety_notes",
        ]
        widgets = {
            "kind": forms.Select(attrs={"class": "select"}),
            "category": forms.Select(attrs={"class": "select"}),
            "neighborhood": forms.TextInput(attrs={"class": "input"}),
            "title": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "e.g. Mitutoyo Digital Caliper 150mm",
                }
            ),
            "subtitle": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "One-line summary of capability or included accessories",
                }
            ),
            "description": forms.Textarea(
                attrs={
                    "class": "textarea",
                    "rows": 4,
                    "placeholder": "Describe tolerances, accessories, or session outcomes...",
                }
            ),
            "credits_per_unit": forms.NumberInput(
                attrs={"class": "input", "min": "1", "max": "25"}
            ),
            "deposit_credits": forms.NumberInput(
                attrs={"class": "input", "min": "0", "max": "25"}
            ),
            "condition": forms.Select(attrs={"class": "select"}),
            "image": forms.ClearableFileInput(attrs={"class": "input"}),
            "image_url": forms.URLInput(
                attrs={"class": "input", "placeholder": "https://images.unsplash.com/..."}
            ),
            "safety_notes": forms.TextInput(
                attrs={
                    "class": "input",
                    "placeholder": "Protective eyewear required, bring laptop, etc.",
                }
            ),
        }
