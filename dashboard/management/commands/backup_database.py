import os
from datetime import datetime
from io import StringIO
from pathlib import Path

from django.conf import settings
from django.core.management import BaseCommand, call_command


class Command(BaseCommand):
    help = "Export the Django database to a dated JSON backup file. Uploaded media is not included."

    def add_arguments(self, parser):
        parser.add_argument("--output-dir", default=str(settings.BASE_DIR / "backups"))

    def handle(self, *args, **options):
        output_dir = Path(options["output_dir"]).expanduser().resolve()
        output_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            output_dir.chmod(0o700)
        except OSError:
            pass
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        destination = output_dir / f"thutohub-backup-{timestamp}.json"
        data = StringIO()
        call_command("dumpdata", format="json", indent=2, natural_foreign=True, natural_primary=True, stdout=data)
        descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as backup:
            backup.write(data.getvalue())
        self.stdout.write(self.style.SUCCESS(f"Database backup written to {destination}"))
