from django.contrib import admin

from .models import FeeItem, Invoice, Payment


@admin.register(FeeItem)
class FeeItemAdmin(admin.ModelAdmin):
    list_display = ("name", "amount", "grade", "class_group", "is_active")
    list_filter = ("grade", "is_active")
    search_fields = ("name", "description")


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("learner", "description", "period", "amount", "due_date")
    list_filter = ("period", "due_date")
    search_fields = ("learner__username", "learner__first_name", "learner__last_name", "description")
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("invoice", "amount", "method", "paid_at", "reference", "received_by")
    list_filter = ("method", "paid_at")
