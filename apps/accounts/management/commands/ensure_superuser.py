import os
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Create the initial superuser idempotently without failing on repeat deploys."""

    help = "Create superuser from DJANGO_SUPERUSER_* env vars only if it does not already exist."

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip().lower()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        if not (username and email and password):
            self.stdout.write("Skipping ensure_superuser: DJANGO_SUPERUSER_* variables not fully set.")
            return

        User = get_user_model()
        if User.objects.filter(username=username).exists() or User.objects.filter(email__iexact=email).exists():
            self.stdout.write(f"Superuser '{username}' already exists; skipping creation.")
            return

        user = User.objects.create_superuser(username=username, email=email, password=password)
        if hasattr(user, "role") and hasattr(User, "Role"):
            user.role = User.Role.ADMIN
            user.save(update_fields=["role"])
        self.stdout.write(self.style.SUCCESS(f"Superuser '{username}' created successfully."))
