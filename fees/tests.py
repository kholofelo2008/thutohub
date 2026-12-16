from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.core import mail

from accounts.models import User
from dashboard.models import ClassGroup
from school.models import SchoolSettings
from .models import FeeItem, Invoice, Payment
from .services import generate_monthly_invoices, learner_balance


class FeeManagementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(username="fees-admin", password="test-pass", role="admin")
        self.parent = User.objects.create_user(username="fee-parent", password="test-pass", role="parent", email="parent@example.test")
        self.other_parent = User.objects.create_user(username="other-parent", password="test-pass", role="parent")
        self.learner = User.objects.create_user(username="fee-learner", password="test-pass", role="learner", grade="grade_5")
        self.other_learner = User.objects.create_user(username="unlinked-learner", password="test-pass", role="learner", grade="grade_5")
        self.parent.children.add(self.learner)
        self.school_class = ClassGroup.objects.create(name="Grade 5A", grade="grade_5", year=2026)
        self.school_class.learners.add(self.learner)
        self.grade_item = FeeItem.objects.create(name="School fees", amount="1000.00", grade="grade_5")

    def test_monthly_generation_targets_grade_and_is_idempotent(self):
        created = generate_monthly_invoices(date(2026, 3, 1))
        self.assertEqual(created, 2)
        self.assertEqual(generate_monthly_invoices(date(2026, 3, 1)), 0)
        self.assertEqual(Invoice.objects.filter(fee_item=self.grade_item).count(), 2)
        self.assertEqual(Invoice.objects.get(learner=self.learner, fee_item=self.grade_item).due_date, date(2026, 3, 14))

    def test_class_item_targets_only_members(self):
        item = FeeItem.objects.create(name="Trip", amount="250.00", class_group=self.school_class)
        self.assertEqual(generate_monthly_invoices(date(2026, 4, 1)), 3)
        self.assertTrue(Invoice.objects.filter(learner=self.learner, fee_item=item).exists())
        self.assertFalse(Invoice.objects.filter(learner=self.other_learner, fee_item=item).exists())

    def test_payment_updates_running_balance(self):
        invoice = Invoice.objects.create(learner=self.learner, fee_item=self.grade_item, description="School fees", amount="1000.00", period=date(2026, 1, 1), due_date=date(2026, 1, 14))
        Payment.objects.create(invoice=invoice, amount="350.00", method="eft", paid_at=date(2026, 1, 5), reference="EFT-101")
        invoice.refresh_from_db()
        self.assertEqual(invoice.balance_due, Decimal("650.00"))
        self.assertEqual(learner_balance(self.learner), Decimal("650.00"))

    def test_statement_html_pdf_and_private_parent_scope(self):
        Invoice.objects.create(learner=self.learner, fee_item=self.grade_item, description="School fees", amount="1000.00", period=date(2026, 1, 1), due_date=date(2026, 1, 14))
        self.client.force_login(self.parent)
        response = self.client.get(reverse("fees:statement", args=[self.learner.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Running balance")
        pdf = self.client.get(reverse("fees:statement", args=[self.learner.pk]) + "?format=pdf")
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")
        denied = self.client.get(reverse("fees:statement", args=[self.other_learner.pk]))
        self.assertEqual(denied.status_code, 404)

    def test_csv_report_requires_admin_and_contains_totals(self):
        Invoice.objects.create(learner=self.learner, fee_item=self.grade_item, description="School fees", amount="1000.00", period=date(2026, 1, 1), due_date=date(2026, 1, 14))
        self.client.force_login(self.parent)
        self.assertEqual(self.client.get(reverse("fees:report_csv")).status_code, 403)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("fees:report_csv"))
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"TOTAL OUTSTANDING", response.content)
        self.assertIn(b"1000.00", response.content)

    def test_payment_recording_admin_only(self):
        invoice = Invoice.objects.create(learner=self.learner, fee_item=self.grade_item, description="School fees", amount="1000.00", period=date(2026, 1, 1), due_date=date(2026, 1, 14))
        data = {"amount": "100.00", "method": "cash", "paid_at": "2026-01-05", "reference": "cash-1"}
        self.client.force_login(self.parent)
        self.assertEqual(self.client.post(reverse("fees:record_payment", args=[invoice.pk]), data).status_code, 403)
        self.client.force_login(self.admin)
        self.client.post(reverse("fees:record_payment", args=[invoice.pk]), data)
        self.assertEqual(invoice.payments.get().reference, "cash-1")


class FeeReminderTests(TestCase):
    def test_reminders_only_to_linked_parents_with_balance_and_can_be_disabled(self):
        parent = User.objects.create_user(username="notify-parent", password="x", role="parent", email="notify@example.test")
        learner = User.objects.create_user(username="notify-child", password="x", role="learner", grade="grade_2")
        parent.children.add(learner)
        item = FeeItem.objects.create(name="Tuition", amount="150.00", grade="grade_2")
        invoice = Invoice.objects.create(learner=learner, fee_item=item, description="Tuition", amount="150.00", period=date(2026, 1, 1), due_date=date(2026, 1, 14))
        from .services import send_fee_reminders
        self.assertEqual(send_fee_reminders(), 1)
        self.assertEqual(mail.outbox[-1].to, ["notify@example.test"])
        school = SchoolSettings.get_solo(); school.email_fee_reminders_enabled = False; school.save()
        self.assertEqual(send_fee_reminders(), 0)
        self.assertEqual(len(mail.outbox), 1)
