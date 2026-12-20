"""Run with Vercel's production environment from vercel/buildwisely. Use --plan to inspect first."""
import os
from pathlib import Path
import secrets
import sys

if not os.environ.get("DATABASE_URL"):
    raise SystemExit("No hosted database connected.")
if os.getenv("BUILDWISE_LOCAL_TEST"):
    raise SystemExit("Unset the local test switch before production migrations.")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vercel" / "buildwisely"))
os.environ["DJANGO_SETTINGS_MODULE"] = "portal_settings"
# Migrations never issue tokens. Vercel keeps the real signing key server-side.
os.environ["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(48)
if os.environ.get("DATABASE_URL_UNPOOLED"):
    os.environ["DATABASE_URL"] = os.environ["DATABASE_URL_UNPOOLED"]

import django
from django.core.management import call_command
from django.db import connection

django.setup()
tables = set(connection.introspection.table_names())
if tables and "authentication_customuser" not in tables:
    raise SystemExit("Unexpected database contents. Check the selected project.")
if sys.argv[1:] == ["--plan"]:
    call_command("migrate", plan=True, interactive=False)
    raise SystemExit(0)
if sys.argv[1:]:
    raise SystemExit("Expected --plan or no arguments.")
call_command("migrate", interactive=False)
call_command("migrate", check_unapplied=True, interactive=False)
