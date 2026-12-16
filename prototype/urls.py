from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from admissions import views as admission_views
urlpatterns=[path('admin/',admin.site.urls),path('',include('core.urls')),path('',include('accounts.urls')),path('chat/',include('chat.urls')),path('announcements/',include('announcements.urls')),path('admissions/',include('admissions.urls')),path('resources/',include('resources.urls')),path('dashboard/',include('dashboard.urls')),path('fees/',include('fees.urls')),path('school/',include('school.urls'))]
