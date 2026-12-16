import logging

from django.db import transaction
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Announcement

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Announcement)
def notify_targeted_audience(sender, instance, created, **kwargs):
    if created and instance.is_active:
        announcement_id = instance.pk
        transaction.on_commit(lambda: _send_announcement_email(announcement_id))


def _send_announcement_email(announcement_id):
    from school.notifications import notify_announcement

    try:
        announcement = Announcement.objects.get(pk=announcement_id)
        notify_announcement(announcement)
    except Exception:
        logger.exception("Could not send announcement email for announcement %s", announcement_id)
