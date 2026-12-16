from django.db.models.signals import pre_save
from django.dispatch import receiver

from .models import AttendanceRecord


@receiver(pre_save, sender=AttendanceRecord)
def remember_previous_attendance_status(sender, instance, **kwargs):
    if instance.pk:
        instance._previous_status = sender.objects.filter(pk=instance.pk).values_list("status", flat=True).first()
    else:
        instance._previous_status = None
