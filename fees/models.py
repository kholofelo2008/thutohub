from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from accounts.models import User


class FeeItem(models.Model):
    name = models.CharField(max_length=140)
    description = models.CharField(max_length=300, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    grade = models.CharField(max_length=20, choices=User.GRADE_CHOICES, blank=True, null=True)
    class_group = models.ForeignKey("dashboard.ClassGroup", on_delete=models.CASCADE, blank=True, null=True, related_name="fee_items")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def clean(self):
        super().clean()
        if bool(self.grade) == bool(self.class_group_id):
            raise ValidationError("Choose exactly one target: a grade or a class.")

    def __str__(self):
        target = self.class_group.name if self.class_group_id else self.get_grade_display()
        return f"{self.name} ({target})"


class Invoice(models.Model):
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="fee_invoices", limit_choices_to={"role": "learner"})
    fee_item = models.ForeignKey(FeeItem, on_delete=models.PROTECT, related_name="invoices")
    description = models.CharField(max_length=180)
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    period = models.DateField(help_text="First day of the invoiced month")
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-period", "learner__last_name", "learner__first_name"]
        constraints = [models.UniqueConstraint(fields=["learner", "fee_item", "period"], name="unique_learner_fee_period")]

    def clean(self):
        super().clean()
        if self.period and self.period.day != 1:
            raise ValidationError({"period": "Invoice period must be the first day of a month."})

    @property
    def amount_paid(self):
        return sum((payment.amount for payment in self.payments.all()), Decimal("0.00"))

    @property
    def balance_due(self):
        return max(self.amount - self.amount_paid, Decimal("0.00"))

    def __str__(self):
        return f"{self.learner} — {self.description} ({self.period:%Y-%m})"


class Payment(models.Model):
    METHOD_CHOICES = [("cash", "Cash"), ("eft", "EFT"), ("card", "Card")]
    invoice = models.ForeignKey(Invoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    paid_at = models.DateField()
    reference = models.CharField(max_length=100, blank=True)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="fee_payments_received")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-paid_at", "-created_at"]

    def clean(self):
        super().clean()
        if self.invoice_id and self.amount and self.amount > self.invoice.balance_due:
            raise ValidationError({"amount": "Payment cannot exceed the invoice balance."})

    def __str__(self):
        return f"{self.invoice.learner} — R{self.amount} ({self.get_method_display()})"
