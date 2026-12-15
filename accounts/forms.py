from django import forms
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.utils import timezone
from .models import User

class RegisterForm(UserCreationForm):
    phone_number = forms.CharField(max_length=15, required=False)
    privacy_consent = forms.BooleanField(required=True, label='I have read the privacy notice and consent to ThutoHub processing my information for school communication.')
    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2', 'phone_number']
    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = 'parent'
        user.privacy_consent_at = timezone.now()
        if commit: user.save()
        return user

class LoginForm(AuthenticationForm):
    pass
