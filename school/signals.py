import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from dashboard.models import AttendanceRecord

logger = logging.getLogger(__name__)


@receiver(post_save, sender=AttendanceRecord)
def notify_parent_when_absent(sender, instance, created, **kwargs):
    previous = getattr(instance, "_previous_status", None)
    if instance.status == "absent" and (created or previous != "absent"):
        transaction.on_commit(lambda: _send_absence_email(instance.pk))


def _send_absence_email(attendance_id):
    from .notifications import notify_absence

    try:
        notify_absence(attendance_id)
    except Exception:
        logger.exception("Could not send absence email for attendance record %s", attendance_id)
