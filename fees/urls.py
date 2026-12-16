from django.urls import path

from . import views

app_name = "fees"
urlpatterns = [
    path("admin/", views.fee_admin, name="admin"),
    path("learners/<int:learner_id>/statement/", views.learner_statement, name="statement"),
    path("reports/balances.csv", views.fee_report_csv, name="report_csv"),
    path("invoices/<int:invoice_id>/payments/", views.record_payment, name="record_payment"),
]
