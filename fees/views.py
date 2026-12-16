import csv
from datetime import date
from decimal import Decimal
from io import BytesIO

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Prefetch
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from accounts.models import User
from school.models import SchoolSettings
from .forms import FeeItemForm, InvoiceGenerationForm, PaymentForm
from .models import FeeItem, Invoice, Payment
from .services import generate_monthly_invoices, learner_balance, send_fee_reminders


def _is_admin(user):
    return user.is_authenticated and (user.is_superuser or user.role == "admin")


def _can_view_learner(user, learner):
    return (
        _is_admin(user)
        or (user.role == "parent" and learner.parents.filter(pk=user.pk).exists())
        or (user.role == "learner" and user.pk == learner.pk)
    )


def _invoice_queryset():
    return Invoice.objects.select_related("learner", "fee_item").prefetch_related("payments")


@login_required
def fee_admin(request):
    if not _is_admin(request.user):
        return HttpResponse("Forbidden", status=403)
    generation_form = InvoiceGenerationForm()
    fee_item_form = FeeItemForm()
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "generate":
            generation_form = InvoiceGenerationForm(request.POST)
            if generation_form.is_valid():
                count = generate_monthly_invoices(generation_form.cleaned_data["month"])
                messages.success(request, f"Created {count} invoice(s). Existing invoices were left unchanged.")
                return redirect("fees:admin")
        elif action == "add_item":
            fee_item_form = FeeItemForm(request.POST)
            if fee_item_form.is_valid():
                fee_item_form.save()
                messages.success(request, "Fee item added.")
                return redirect("fees:admin")
        elif action == "send_reminders":
            try:
                count = send_fee_reminders()
                messages.success(request, f"Sent {count} fee reminder email(s).")
            except Exception:
                messages.error(request, "Email could not be sent. Check the configured email settings and logs.")
            return redirect("fees:admin")
    invoices = list(_invoice_queryset())
    for invoice in invoices:
        invoice.paid_total = invoice.amount_paid
        invoice.balance_total = invoice.balance_due
    total_owed = sum((invoice.balance_total for invoice in invoices), Decimal("0.00"))
    return render(request, "fees/admin.html", {
        "invoices": invoices,
        "total_owed": total_owed,
        "generation_form": generation_form,
        "fee_item_form": fee_item_form,
        "fee_items": FeeItem.objects.select_related("class_group"),
    })


@login_required
@require_POST
def record_payment(request, invoice_id):
    if not _is_admin(request.user):
        return HttpResponse("Forbidden", status=403)
    with transaction.atomic():
        invoice = get_object_or_404(Invoice.objects.select_for_update(), pk=invoice_id)
        form = PaymentForm(request.POST, invoice=invoice)
        if form.is_valid():
            payment = form.save(commit=False)
            payment.invoice = invoice
            payment.received_by = request.user
            try:
                payment.full_clean()
                payment.save()
                messages.success(request, f"Payment of R{payment.amount:.2f} recorded.")
            except ValidationError as error:
                messages.error(request, "; ".join(error.messages))
        else:
            messages.error(request, "Payment was not recorded. Check the amount, method and date.")
    return redirect("fees:admin")


def _statement_data(learner):
    invoices = list(_invoice_queryset().filter(learner=learner).order_by("period", "pk"))
    running = Decimal("0.00")
    for invoice in invoices:
        invoice.paid_total = invoice.amount_paid
        invoice.balance_total = invoice.balance_due
        running += invoice.balance_total
        invoice.running_balance = running
    return invoices, running


def _authorized_learner_or_404(request, learner):
    if not _can_view_learner(request.user, learner):
        raise Http404


@login_required
def learner_statement(request, learner_id):
    learner = get_object_or_404(User, pk=learner_id, role="learner")
    _authorized_learner_or_404(request, learner)
    invoices, balance = _statement_data(learner)
    school = SchoolSettings.get_solo()
    if request.GET.get("format") == "pdf":
        return _statement_pdf(learner, invoices, balance, school)
    return render(request, "fees/statement.html", {
        "learner": learner,
        "invoices": invoices,
        "balance": balance,
        "school": school,
    })


def _add_school_logo(story, school):
    if school.logo:
        try:
            school.logo.open("rb")
            logo_data = BytesIO(school.logo.read())
            school.logo.close()
            image = Image(logo_data, width=35 * mm, height=18 * mm, kind="proportional")
            image.hAlign = "LEFT"
            story.append(image)
            story.append(Spacer(1, 3 * mm))
        except (OSError, ValueError):
            pass


def _statement_pdf(learner, invoices, balance, school):
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=A4, rightMargin=18 * mm, leftMargin=18 * mm)
    styles = getSampleStyleSheet()
    story = []
    _add_school_logo(story, school)
    story.extend([
        Paragraph(school.name, styles["Title"]),
        Paragraph("Learner fee statement", styles["Heading2"]),
        Paragraph(f"{learner.get_full_name() or learner.username} · {learner.get_grade_display() or 'Grade not set'}", styles["Normal"]),
        Paragraph(f"{school.address.replace(chr(10), '<br/>') if school.address else ''} {school.phone}", styles["Normal"]),
        Spacer(1, 6 * mm),
    ])
    rows = [["Month", "Item", "Charge (R)", "Paid (R)", "Balance (R)", "Running (R)"]]
    for invoice in invoices:
        rows.append([
            invoice.period.strftime("%b %Y"), invoice.description,
            f"{invoice.amount:.2f}", f"{invoice.paid_total:.2f}",
            f"{invoice.balance_total:.2f}", f"{invoice.running_balance:.2f}",
        ])
    rows.append(["", "Total outstanding", "", "", f"{balance:.2f}", ""])
    table = Table(rows, repeatRows=1, colWidths=[22 * mm, 52 * mm, 23 * mm, 23 * mm, 23 * mm, 24 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#173b66")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ccd5df")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f3f6f9")]),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (1, -1), (-2, -1), "Helvetica-Bold"),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    if school.banking_details:
        story += [Spacer(1, 8 * mm), Paragraph("Banking details", styles["Heading3"]), Paragraph(school.banking_details.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br/>"), styles["Normal"])]
    document.build(story)
    response = HttpResponse(output.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{learner.username}-fee-statement.pdf"'
    return response


@login_required
def fee_report_csv(request):
    if not _is_admin(request.user):
        return HttpResponse("Forbidden", status=403)
    learners = User.objects.filter(role="learner").prefetch_related(
        Prefetch("fee_invoices", queryset=_invoice_queryset().order_by("period"))
    ).order_by("last_name", "first_name", "username")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="thutohub-fee-balances.csv"'
    writer = csv.writer(response)
    writer.writerow(["Learner", "Username", "Grade", "Invoiced (ZAR)", "Paid (ZAR)", "Balance (ZAR)", "Status"])
    total_owed = Decimal("0.00")
    for learner in learners:
        invoices = list(learner.fee_invoices.all())
        billed = sum((item.amount for item in invoices), Decimal("0.00"))
        paid = sum((item.amount_paid for item in invoices), Decimal("0.00"))
        balance = sum((item.balance_due for item in invoices), Decimal("0.00"))
        total_owed += balance
        status = "No invoices" if not invoices else ("Owing" if balance else "Paid")
        writer.writerow([learner.get_full_name() or learner.username, learner.username, learner.get_grade_display(), f"{billed:.2f}", f"{paid:.2f}", f"{balance:.2f}", status])
    writer.writerow(["TOTAL OUTSTANDING", "", "", "", "", f"{total_owed:.2f}", ""])
    return response
