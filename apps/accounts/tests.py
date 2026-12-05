import os
from io import StringIO
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase


class EnsureSuperuserCommandTests(TestCase):
    def test_ensure_superuser_is_idempotent(self):
        User = get_user_model()
        env = {
            "DJANGO_SUPERUSER_USERNAME": "renderadmin",
            "DJANGO_SUPERUSER_EMAIL": "renderadmin@smartarena.co.tz",
            "DJANGO_SUPERUSER_PASSWORD": "StrongPass!123",
        }
        with patch.dict(os.environ, env, clear=False):
            out1 = StringIO()
            call_command("ensure_superuser", stdout=out1)
            self.assertIn("created successfully", out1.getvalue())
            self.assertEqual(User.objects.filter(username="renderadmin").count(), 1)

            # Second run must succeed without raising CommandError
            out2 = StringIO()
            call_command("ensure_superuser", stdout=out2)
            self.assertIn("already exists; skipping creation", out2.getvalue())
            self.assertEqual(User.objects.filter(username="renderadmin").count(), 1)
