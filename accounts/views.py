from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.urls import reverse_lazy
from django.views.generic import CreateView, DetailView
from django.views.generic.edit import UpdateView
from .forms import RegisterForm, LoginForm
from .models import User

class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model=User
    fields=['first_name','last_name','email','phone_number','profile_picture']
    template_name='accounts/profile.html'
    success_url=reverse_lazy('accounts:profile')
    def get_object(self): return self.request.user
    def form_valid(self, form):
        messages.success(self.request,'Your profile has been updated.')
        return super().form_valid(form)

class RegisterView(CreateView):
    form_class=RegisterForm
    template_name='accounts/register.html'
    success_url=reverse_lazy('accounts:login')
    def form_valid(self, form):
        messages.success(self.request,'Account created. Please log in.')
        return super().form_valid(form)
    def form_invalid(self, form):
        messages.error(self.request,'Please correct the errors below.')
        return super().form_invalid(form)

class CustomLoginView(LoginView):
    form_class=LoginForm
    template_name='accounts/login.html'
    def get_success_url(self): return reverse_lazy('dashboard:home')

class CustomLogoutView(LogoutView):
    next_page=reverse_lazy('accounts:login')

class ProfileView(LoginRequiredMixin, DetailView):
    model=User
    template_name='accounts/profile.html'
    def get_object(self): return self.request.user
