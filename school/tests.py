from datetime import date
from unittest.mock import patch

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from announcements.models import Announcement
from dashboard.models import AttendanceRecord, ClassGroup
from .models import SchoolSettings
from .notifications import notify_announcement


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class SchoolFeatureTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="school-admin", password="test-pass", role="admin")
        self.teacher = User.objects.create_user(username="school-teacher", password="test-pass", role="teacher")
        self.parent = User.objects.create_user(username="school-parent", password="test-pass", role="parent", email="family@example.test")
        self.child = User.objects.create_user(username="school-child", password="test-pass", role="learner", grade="grade_5")
        self.parent.children.add(self.child)
        self.group = ClassGroup.objects.create(name="5A", grade="grade_5", year=2026, class_teacher=self.teacher)
        self.group.learners.add(self.child)

    def test_school_settings_page_is_admin_only_and_saves_notification_switches(self):
        url = reverse("school:settings")
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(url).status_code, 200)
        response = self.client.post(url, {"name": "Mokoena Primary", "address": "Pretoria", "phone": "012 555 1000", "banking_details": "Bank: Example", "email_fee_reminders_enabled": "on", "email_absence_enabled": "on"})
        self.assertEqual(response.status_code, 302)
        settings = SchoolSettings.get_solo()
        self.assertEqual(settings.name, "Mokoena Primary")
        self.assertFalse(settings.email_announcement_enabled)

    def test_absence_notice_sends_on_transition_only_and_toggle_disables_it(self):
        with self.captureOnCommitCallbacks(execute=True):
            record = AttendanceRecord.objects.create(class_group=self.group, learner=self.child, date=date(2026, 3, 2), status="absent", marked_by=self.teacher)
        self.assertEqual(len(mail.outbox), 1)
        record.save()
        self.assertEqual(len(mail.outbox), 1)
        school = SchoolSettings.get_solo(); school.email_absence_enabled = False; school.save()
        with self.captureOnCommitCallbacks(execute=True):
            AttendanceRecord.objects.create(class_group=self.group, learner=self.child, date=date(2026, 3, 3), status="absent", marked_by=self.teacher)
        self.assertEqual(len(mail.outbox), 1)

    def test_announcement_targets_parents_by_grade_and_toggle(self):
        with self.captureOnCommitCallbacks(execute=True):
            announcement = Announcement.objects.create(title="Meeting", content="Please attend", author=self.admin, target_role="parents", grade="grade_5")
        self.assertEqual([m.to for m in mail.outbox], [["family@example.test"]])
        self.assertEqual(notify_announcement(announcement), 1)
        self.assertEqual(mail.outbox[-1].to, ["family@example.test"])
        school = SchoolSettings.get_solo(); school.email_announcement_enabled = False; school.save()
        self.assertEqual(notify_announcement(announcement), 0)

    def test_mail_backend_failure_does_not_block_attendance_save(self):
        with patch("school.notifications.send_mail", side_effect=RuntimeError("offline")):
            with self.captureOnCommitCallbacks(execute=True):
                record = AttendanceRecord.objects.create(class_group=self.group, learner=self.child, date=date(2026, 3, 4), status="absent", marked_by=self.teacher)
        self.assertTrue(AttendanceRecord.objects.filter(pk=record.pk).exists())
