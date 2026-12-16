from calendar import monthrange
from datetime import date
from decimal import Decimal

from django.core.mail import send_mail
from django.db import transaction

from accounts.models import User
from school.models import SchoolSettings
from .models import FeeItem, Invoice


def generate_monthly_invoices(period: date) -> int:
    """Create one invoice per matching learner/item for the selected month."""
    if period.day != 1:
        raise ValueError("Invoice period must be the first day of a month.")
    last_day = monthrange(period.year, period.month)[1]
    due_date = date(period.year, period.month, min(14, last_day))
    learners = User.objects.filter(role="learner")
    created_count = 0
    with transaction.atomic():
        for item in FeeItem.objects.filter(is_active=True).select_related("class_group"):
            if item.class_group_id:
                matching_learners = item.class_group.learners.filter(role="learner")
            else:
                matching_learners = learners.filter(grade=item.grade)
            for learner in matching_learners.iterator():
                _, created = Invoice.objects.get_or_create(
                    learner=learner,
                    fee_item=item,
                    period=period,
                    defaults={
                        "description": item.name,
                        "amount": item.amount,
                        "due_date": due_date,
                    },
                )
                created_count += int(created)
    return created_count


def learner_balance(learner: User) -> Decimal:
    invoices = learner.fee_invoices.prefetch_related("payments")
    return sum((invoice.balance_due for invoice in invoices), Decimal("0.00"))


def send_fee_reminders() -> int:
    """Send an individual balance reminder to each linked parent with an email."""
    school = SchoolSettings.get_solo()
    if not school.email_fee_reminders_enabled:
        return 0
    sent = 0
    for learner in User.objects.filter(role="learner").prefetch_related("parents", "fee_invoices__payments"):
        balance = learner_balance(learner)
        if balance <= 0:
            continue
        child_name = learner.get_full_name() or learner.username
        for parent in learner.parents.all():
            if not parent.email:
                continue
            send_mail(
                subject=f"Fee balance for {child_name} — {school.name}",
                message=(
                    f"Dear {parent.get_full_name() or parent.username},\n\n"
                    f"Our records show a fee balance of R{balance:.2f} for {child_name}. "
                    "Please contact the school if you believe this is incorrect.\n\n"
                    f"{school.name}\n{school.phone}"
                ),
                from_email=None,
                recipient_list=[parent.email],
                fail_silently=False,
            )
            sent += 1
    return sent
