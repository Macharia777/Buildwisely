"""Create the first admin of the live site. Run it yourself: the password is shown once, only to you.

Start it with create-live-admin.cmd, after migrate-portals.py.
"""
import os
from pathlib import Path
import secrets
import sys

if not os.environ.get("DATABASE_URL"):
    raise SystemExit("No hosted database connected.")
if os.getenv("BUILDWISE_LOCAL_TEST"):
    raise SystemExit("Unset the local test switch first.")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "vercel" / "buildwisely"))
os.environ["DJANGO_SETTINGS_MODULE"] = "portal_settings"
# Creating an account never issues tokens. Vercel keeps the real signing key server-side.
os.environ["DJANGO_SECRET_KEY"] = secrets.token_urlsafe(48)

import django
django.setup()
from apps.authentication.models import CustomUser
from apps.authentication.views import generate_password

if CustomUser.objects.filter(role="ADMIN", is_active=True).exists():
    raise SystemExit("An active admin already exists. Use the admin portal to add another.")
email = input("Admin email: ").strip().lower()
if "@" not in email:
    raise SystemExit("Enter a full email address.")
if CustomUser.objects.filter(email__iexact=email).exists():
    raise SystemExit("This email already has an account. Choose another one.")
password = generate_password()
CustomUser.objects.create_user(
    email=email, password=password, role="ADMIN", is_staff=True,
    first_name=input("First name: ").strip(), last_name=input("Last name: ").strip())
print("\nAdmin created. Sign in at /admin and change this password on the Password page.")
print("Password:", password)
