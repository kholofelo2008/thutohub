# ThutoHub

ThutoHub is a mobile-friendly school portal for small private schools, tutoring centres and creches in South Africa. It provides role-based accounts for school admins, teachers, parents and learners. Each installation is configured for one school; multi-school tenancy and school-level billing are not implemented yet.

## Features

- Public school landing page and saved demo requests.
- Parent registration with required privacy consent; school staff create teacher and learner accounts.
- Role-specific dashboards, linked parent/child accounts and grade-aware announcements/resources.
- Class groups, teacher-specific attendance registers (present, absent, late), assessment marks and printable term reports.
- School admin tools to create classes and accounts, plus a CSV learner importer.
- Admission applications with authenticated document access; teachers and learners can message within shared classes.
- Dark/light theme, responsive Bootstrap UI and WhiteNoise static assets.

## Local setup

Requires Python 3.12 or newer.

```bash
git clone https://github.com/kholofelo2008/thutohub.git
cd thutohub
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set SECRET_KEY to a strong unique value before exposing the app.
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000. The privacy notice is at `/privacy/`, login at `/login/`, and the role-aware dashboard entry at `/dashboard/`. Environment variables are read from the process environment; the sample `.env` file is documentation only and is not loaded automatically by Django.

## Seed demo data

Run this only in a local/demo database, never in a production school database:

```bash
python manage.py seed_demo
```

The command creates fictional accounts and school data. All four demo accounts use the intentionally shared demo password `ThutoHubDemo2026!`:

| Role | Username | Password |
|---|---|---|
| School admin | `demo_admin` | `ThutoHubDemo2026!` |
| Teacher | `demo_teacher` | `ThutoHubDemo2026!` |
| Parent | `demo_parent` | `ThutoHubDemo2026!` |
| Learner | `demo_learner` | `ThutoHubDemo2026!` |

Change these credentials or use a disposable database before any external demonstration. The demo seed is idempotent for its fixed demo accounts.

## Bulk learner import

In the school admin dashboard select **Import learners CSV**. Include a header row with `username,email,first_name,last_name,grade`. Imported accounts have unusable passwords so the admin must arrange a secure credential reset. Accepted grade values are the internal choices such as `grade_5`.

## Production/Render preparation

`render.yaml` and `build.sh` define a Django/Gunicorn service and PostgreSQL database. Set `SECRET_KEY`, `DATABASE_URL`, `ALLOWED_HOSTS`, and `DEBUG=False` in the production environment. No deployment has been performed. The default Render filesystem is ephemeral; configure persistent/object storage (and backups) for uploaded admission documents and learner files before production use.

Before launch, have the school review the privacy notice and retention practices for its POPIA obligations, configure email/password reset, TLS and backups, and change/remove seeded demo credentials. This project stores sensitive learner data and uploaded identity documents.

## Checks and tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py collectstatic --noinput
python manage.py test
```

GitHub Actions runs the same checks and tests on Python 3.12 and 3.13.

## Screenshots

Screenshots are not included in this source update. Capture the landing page and each role dashboard after running `seed_demo` and add them to `screenshots/` for sales materials.


## Fees, family portal, and school settings

School administrators can define active fee items for one grade or one class under **Fees**, generate invoices for any calendar month, and record cash, EFT, or card payments. Invoice generation is safe to repeat for the same month. The fee report page shows balances and downloads a CSV; each learner statement shows charges, payments, a running balance, and school banking details, with a PDF download. Learners and linked parents can view a statement; a parent cannot access another family's statement or term report. Treat account links and uploaded files as private school records.

Parents can use the mobile-first dashboard to view each linked child's balance, statement, attendance, latest marks, term report, and targeted announcements. Term reports support teacher comments and private PDF downloads with school identity and attendance totals. School administrators can configure the school name, logo, contact information, bank details, and three email-notification toggles at **School settings**.

Email delivery uses Django's environment-configured backend (console output by default locally). Configure these environment values in the runtime to send real email; do not commit credentials:

```text
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.org
EMAIL_PORT=587
EMAIL_HOST_USER=...
EMAIL_HOST_PASSWORD=...
EMAIL_USE_TLS=true
DEFAULT_FROM_EMAIL=ThutoHub <no-reply@example.org>
EMAIL_TIMEOUT=10
```

Fee reminders are sent from the admin Fees page to linked parents when their child has a balance. Absence notices are sent on a new transition to absent, and active announcements email the audience they target. Each type can be disabled independently in School settings. A backend outage is logged and does not prevent an attendance record or announcement from being saved. SMTP service may have provider-specific rate or delivery limits.

## Database backups on Render

The `backup_database` management command writes a timestamped JSON database export (not uploaded media) into a private directory/file with restrictive permissions. For example, test locally with:

```bash
python manage.py backup_database --output-dir ./backups
```

To run daily on Render, create a **Cron Job** using the same repository/branch and Python runtime as the web service, build command `pip install -r requirements.txt`, and command `python manage.py backup_database --output-dir /opt/render/project/src/backups`. Use the same `DATABASE_URL` environment value as the web service. Render's ordinary service filesystem is ephemeral: this cron command alone does **not** provide durable off-instance retention. Configure a persistent disk if supported for the selected service, or arrange a secure offsite copy and retention policy before relying on backups. Never expose the backup directory through a public static/media route; test restoration from an export and separately back up uploaded media.

## Feature tests

The test suite includes fee targeting and invoice idempotency, payment and balance calculation, statement PDF/CSV, parent privacy, report-card PDF and teacher comments, notification recipients/toggles/failure handling, admin settings authorization, backup file permissions, and idempotent demo fee data. Run all checks using the commands above. For a realistic local demo, run `python manage.py seed_demo`; it creates a partially paid monthly school-fee invoice plus an outstanding aftercare invoice.
