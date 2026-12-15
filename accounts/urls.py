from django.urls import path
from .views import RegisterView, CustomLoginView, CustomLogoutView, ProfileView, ProfileUpdateView
app_name='accounts'
urlpatterns=[path('login/',CustomLoginView.as_view(),name='login'),path('register/',RegisterView.as_view(),name='register'),path('logout/',CustomLogoutView.as_view(),name='logout'),path('profile/',ProfileView.as_view(),name='profile'),path('profile/edit/',ProfileUpdateView.as_view(),name='profile_edit')]
