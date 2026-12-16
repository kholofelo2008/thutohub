from django.contrib import admin

from .models import SchoolSettings


@admin.register(SchoolSettings)
class SchoolSettingsAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "email_fee_reminders_enabled", "email_absence_enabled", "email_announcement_enabled")

    def has_add_permission(self, request):
        return not SchoolSettings.objects.exists()
