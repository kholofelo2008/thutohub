import json
import os
import tempfile
from datetime import date
from decimal import Decimal
from pathlib import Path

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from dashboard.models import Assessment, AssessmentMark, AttendanceRecord, ClassGroup, TermReportComment
from fees.models import FeeItem, Invoice, Payment


class TermReportFeatureTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="report-admin", password="test-pass", role="admin")
        self.teacher = User.objects.create_user(username="report-teacher", password="test-pass", role="teacher")
        self.parent = User.objects.create_user(username="report-parent", password="test-pass", role="parent")
        self.other_parent = User.objects.create_user(username="report-other-parent", password="test-pass", role="parent")
        self.learner = User.objects.create_user(username="report-learner", password="test-pass", role="learner", grade="grade_5")
        self.parent.children.add(self.learner)
        self.group = ClassGroup.objects.create(name="Report 5A", grade="grade_5", year=2026, class_teacher=self.teacher)
        self.group.learners.add(self.learner)
        assessment = Assessment.objects.create(class_group=self.group, subject="Mathematics", title="Fractions", term=1, date=date(2026, 2, 10), max_mark=Decimal("20"), created_by=self.teacher)
        AssessmentMark.objects.create(assessment=assessment, learner=self.learner, mark=Decimal("17"))
        AttendanceRecord.objects.create(class_group=self.group, learner=self.learner, date=date(2026, 2, 11), status="present", marked_by=self.teacher)

    def test_teacher_can_save_comment_and_linked_parent_can_download_pdf(self):
        url = reverse("dashboard:term_report", args=[self.learner.pk])
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.post(url + "?year=2026&term=1", {"comment": "Good progress"}).status_code, 302)
        self.assertEqual(TermReportComment.objects.get(learner=self.learner).comment, "Good progress")
        self.client.force_login(self.parent)
        response = self.client.get(url + "?year=2026&term=1&format=pdf")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn(b"report.pdf", response["Content-Disposition"].encode())

    def test_unlinked_parent_cannot_view_html_or_pdf_and_cannot_write_comment(self):
        url = reverse("dashboard:term_report", args=[self.learner.pk])
        self.client.force_login(self.other_parent)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(url + "?format=pdf").status_code, 403)
        self.assertEqual(self.client.post(url, {"comment": "No"}).status_code, 403)


class BackupAndSeedTests(TestCase):
    def test_backup_command_exports_json_and_restricts_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            call_command("backup_database", output_dir=directory, verbosity=0)
            backups = list(Path(directory).glob("thutohub-backup-*.json"))
            self.assertEqual(len(backups), 1)
            self.assertIsInstance(json.loads(backups[0].read_text()), list)
            self.assertEqual(os.stat(backups[0]).st_mode & 0o777, 0o600)
            self.assertEqual(os.stat(directory).st_mode & 0o777, 0o700)

    def test_seed_demo_creates_repeatable_fee_items_invoices_and_payment(self):
        call_command("seed_demo", verbosity=0)
        learner = User.objects.get(username="demo_learner")
        self.assertGreaterEqual(FeeItem.objects.count(), 1)
        self.assertGreaterEqual(Invoice.objects.filter(learner=learner).count(), 1)
        self.assertGreaterEqual(Payment.objects.filter(invoice__learner=learner).count(), 1)
        original_count = Invoice.objects.count()
        call_command("seed_demo", verbosity=0)
        self.assertEqual(Invoice.objects.count(), original_count)


class ParentPortalFeatureTests(TestCase):
    def test_parent_portal_shows_only_own_children_and_balance(self):
        from fees.models import FeeItem, Invoice

        parent = User.objects.create_user(username="portal-parent", password="test-pass", role="parent")
        learner = User.objects.create_user(username="portal-child", password="test-pass", role="learner", grade="grade_5")
        unrelated = User.objects.create_user(username="portal-unrelated", password="test-pass", role="learner", grade="grade_5")
        parent.children.add(learner)
        item = FeeItem.objects.create(name="Tuition", amount=Decimal("500.00"), grade="grade_5")
        Invoice.objects.create(learner=learner, fee_item=item, description="Tuition", amount=Decimal("500.00"), period=date(2026, 1, 1), due_date=date(2026, 1, 14))
        self.client.force_login(parent)
        response = self.client.get(reverse("dashboard:parent"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "R500.00")
        self.assertContains(response, reverse("fees:statement", args=[learner.pk]))
        self.assertNotContains(response, reverse("fees:statement", args=[unrelated.pk]))
