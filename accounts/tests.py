from django.test import TestCase,Client
from django.urls import reverse
from .forms import RegisterForm
from .models import User
class RegistrationTests(TestCase):
    def test_public_signup_always_creates_parent(self):
        form=RegisterForm(data={'username':'parent1','email':'p@example.com','password1':'StrongPass!2026','password2':'StrongPass!2026','phone_number':'','privacy_consent':'on','role':'admin'})
        self.assertTrue(form.is_valid(),form.errors); self.assertEqual(form.save().role,'parent')
    def test_consent_is_required(self):
        form=RegisterForm(data={'username':'parent2','password1':'StrongPass!2026','password2':'StrongPass!2026'})
        self.assertFalse(form.is_valid());self.assertIn('privacy_consent',form.errors)
