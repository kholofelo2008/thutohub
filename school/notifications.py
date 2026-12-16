from django.core.mail import send_mail

from accounts.models import User
from .models import SchoolSettings


def _deliver(subject, message, recipient):
    if not recipient.email:
        return False
    return bool(send_mail(subject, message, None, [recipient.email], fail_silently=False))


def notify_absence(attendance_id):
    from dashboard.models import AttendanceRecord

    school = SchoolSettings.get_solo()
    if not school.email_absence_enabled:
        return 0
    record = AttendanceRecord.objects.select_related("learner").get(pk=attendance_id)
    child = record.learner
    count = 0
    for parent in child.parents.all():
        count += _deliver(
            f"Absence recorded for {child.get_full_name() or child.username} — {school.name}",
            f"An absence was recorded for {child.get_full_name() or child.username} on {record.date:%d %B %Y}.\n\n{school.name}",
            parent,
        )
    return count


def notify_announcement(announcement):
    school = SchoolSettings.get_solo()
    if not school.email_announcement_enabled:
        return 0
    target = announcement.target_role
    if target == "parents":
        recipients = User.objects.filter(role="parent", is_active=True, children__isnull=False)
        if announcement.grade:
            recipients = recipients.filter(children__grade=announcement.grade)
    elif target == "all":
        recipients = User.objects.filter(role__in=["parent", "learner", "teacher", "admin"], is_active=True)
        if announcement.grade:
            recipients = recipients.filter(grade=announcement.grade) | User.objects.filter(
                role="parent", is_active=True, children__grade=announcement.grade
            )
    else:
        recipients = User.objects.filter(role=target[:-1], is_active=True)
        if announcement.grade:
            recipients = recipients.filter(grade=announcement.grade)
    recipients = recipients.exclude(email="").distinct()
    body = f"{announcement.title}\n\n{announcement.content}\n\n{school.name}"
    sent = 0
    for recipient in recipients:
        sent += _deliver(f"{announcement.title} — {school.name}", body, recipient)
    return sent
