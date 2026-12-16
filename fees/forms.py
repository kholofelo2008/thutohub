from datetime import date
from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from dashboard.models import ClassGroup
from .models import FeeItem, Invoice, Payment


class FeeItemForm(forms.ModelForm):
    class Meta:
        model = FeeItem
        fields = ["name", "description", "amount", "grade", "class_group", "is_active"]
        widgets = {"amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"})}

    def clean(self):
        cleaned = super().clean()
        if bool(cleaned.get("grade")) == bool(cleaned.get("class_group")):
            raise ValidationError("Choose exactly one target: a grade or a class.")
        return cleaned


class InvoiceGenerationForm(forms.Form):
    month = forms.CharField(
        label="Invoice month",
        max_length=7,
        initial=date.today().strftime("%Y-%m"),
        widget=forms.TextInput(attrs={"type": "month", "class": "form-control"}),
    )

    def clean_month(self):
        value = self.cleaned_data["month"]
        try:
            year, month = (int(part) for part in value.split("-"))
            return date(year, month, 1)
        except (TypeError, ValueError):
            raise forms.ValidationError("Choose a valid month.")


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["amount", "method", "paid_at", "reference"]
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01", "class": "form-control"}),
            "paid_at": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "reference": forms.TextInput(attrs={"class": "form-control", "maxlength": 100}),
            "method": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, invoice: Invoice, **kwargs):
        self.invoice = invoice
        super().__init__(*args, **kwargs)
        self.fields["paid_at"].initial = date.today()

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= Decimal("0.00"):
            raise forms.ValidationError("Enter a payment greater than zero.")
        if amount > self.invoice.balance_due:
            raise forms.ValidationError("Payment cannot exceed the remaining invoice balance.")
        return amount
