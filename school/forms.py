from django import forms

from .models import SchoolSettings


class SchoolSettingsForm(forms.ModelForm):
    class Meta:
        model = SchoolSettings
        fields = [
            "name", "logo", "address", "phone", "banking_details",
            "email_fee_reminders_enabled", "email_absence_enabled",
            "email_announcement_enabled",
        ]
        widgets = {
            "address": forms.Textarea(attrs={"rows": 3}),
            "banking_details": forms.Textarea(attrs={"rows": 4}),
        }
