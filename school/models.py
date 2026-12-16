from django.core.exceptions import ValidationError
from django.db import models


class SchoolSettings(models.Model):
    """School identity and notification preferences for this single-school install."""

    name = models.CharField(max_length=180, default="ThutoHub School")
    logo = models.ImageField(upload_to="school/", blank=True, null=True)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    banking_details = models.TextField(blank=True)
    email_fee_reminders_enabled = models.BooleanField(default=True)
    email_absence_enabled = models.BooleanField(default=True)
    email_announcement_enabled = models.BooleanField(default=True)

    class Meta:
        verbose_name = "school settings"
        verbose_name_plural = "school settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("School settings cannot be deleted.")

    @classmethod
    def get_solo(cls):
        settings, _ = cls.objects.get_or_create(pk=1)
        return settings

    def __str__(self):
        return self.name
