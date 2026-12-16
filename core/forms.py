from django import forms

from .models import DemoRequest


class DemoRequestForm(forms.ModelForm):
    class Meta:
        model = DemoRequest
        fields = ["school_name", "contact_name", "email", "phone", "message"]
        widgets = {
            "school_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "organization",
                    "placeholder": "School or learning centre",
                }
            ),
            "contact_name": forms.TextInput(
                attrs={"class": "form-control", "autocomplete": "name"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control", "autocomplete": "email"}
            ),
            "phone": forms.TelInput(
                attrs={"class": "form-control", "autocomplete": "tel"}
            ),
            "message": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
        }
